"""
Attendance Service — Smart attendance marking, duplicate prevention,
bulk operations, mark-all-present, and rich query filtering.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from backend.database.models import Attendance, Student, Workshop
from backend.schemas import (
    AttendanceBulkRequest,
    AttendanceCreate,
    AttendanceResponse,
    AttendanceUpdate,
    BulkAttendanceSummary,
    MarkAllPresentRequest,
)
from backend.services.student_service import get_student_or_404
from backend.services.workshop_service import get_workshop_or_404


def build_timestamp(selected_date: Optional[str] = None) -> str:
    """Build YYYY-MM-DD HH:MM:SS timestamp combining selected date and current clock time."""
    now = datetime.now()
    date_part = selected_date if selected_date else now.strftime("%Y-%m-%d")
    time_part = now.strftime("%H:%M:%S")
    return f"{date_part} {time_part}"


def serialize_attendance(record: Attendance) -> AttendanceResponse:
    """Convert an Attendance ORM record (with loaded relations) into AttendanceResponse."""
    return AttendanceResponse(
        attendance_id=record.attendance_id,
        workshop_id=record.workshop_id,
        student_id=record.student_id,
        attendance_status=record.attendance_status,
        attendance_time=record.attendance_time,
        student_name=record.student.name if record.student else None,
        usn=record.student.usn if record.student else None,
        department=record.student.department if record.student else None,
        semester=record.student.semester if record.student else None,
        workshop_title=record.workshop.title if record.workshop else None,
        workshop_date=record.workshop.workshop_date if record.workshop else None,
    )


def mark_attendance(db: Session, payload: AttendanceCreate) -> AttendanceResponse:
    """Mark attendance for a single student in a workshop; rejects duplicates with HTTP 409."""
    get_workshop_or_404(db, payload.workshop_id)
    get_student_or_404(db, payload.student_id)

    duplicate = (
        db.query(Attendance)
        .filter(
            Attendance.workshop_id == payload.workshop_id,
            Attendance.student_id == payload.student_id,
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Attendance already recorded for student ID {payload.student_id} "
                f"in workshop ID {payload.workshop_id}. Use PUT /attendance/{duplicate.attendance_id} to update."
            ),
        )

    record = Attendance(
        workshop_id=payload.workshop_id,
        student_id=payload.student_id,
        attendance_status=payload.attendance_status,
        attendance_time=build_timestamp(payload.attendance_date),
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate attendance entry blocked by database constraint.",
        ) from exc

    return get_attendance(db, record.attendance_id)


def bulk_mark_attendance(
    db: Session, payload: AttendanceBulkRequest
) -> BulkAttendanceSummary:
    """Save attendance for multiple students in one atomic transaction."""
    get_workshop_or_404(db, payload.workshop_id)

    existing_records = (
        db.query(Attendance)
        .filter(Attendance.workshop_id == payload.workshop_id)
        .all()
    )
    existing_map = {rec.student_id: rec for rec in existing_records}

    # Validate student IDs exist
    requested_ids = {item.student_id for item in payload.records}
    valid_students = {
        s_id
        for (s_id,) in db.query(Student.student_id)
        .filter(Student.student_id.in_(requested_ids))
        .all()
    }
    missing_ids = sorted(requested_ids - valid_students)
    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student ID(s) not found: {missing_ids}",
        )

    timestamp = build_timestamp(payload.attendance_date)
    created_count = 0
    updated_count = 0
    skipped_count = 0

    for item in payload.records:
        existing = existing_map.get(item.student_id)
        if existing:
            if payload.update_existing:
                if existing.attendance_status != item.attendance_status:
                    existing.attendance_status = item.attendance_status
                    existing.attendance_time = timestamp
                    updated_count += 1
                else:
                    skipped_count += 1
            else:
                skipped_count += 1
        else:
            db.add(
                Attendance(
                    workshop_id=payload.workshop_id,
                    student_id=item.student_id,
                    attendance_status=item.attendance_status,
                    attendance_time=timestamp,
                )
            )
            created_count += 1

    db.commit()
    return BulkAttendanceSummary(
        workshop_id=payload.workshop_id,
        created_count=created_count,
        updated_count=updated_count,
        skipped_count=skipped_count,
        total_processed=len(payload.records),
        message=(
            f"Saved attendance: {created_count} new, {updated_count} updated, "
            f"{skipped_count} unchanged/skipped."
        ),
    )


def mark_all_present(
    db: Session, payload: MarkAllPresentRequest
) -> BulkAttendanceSummary:
    """Mark all registered students (or a selected subset) as Present for a workshop."""
    get_workshop_or_404(db, payload.workshop_id)

    if payload.student_ids:
        target_ids = list(dict.fromkeys(payload.student_ids))
    else:
        target_ids = [s_id for (s_id,) in db.query(Student.student_id).all()]

    if not target_ids:
        return BulkAttendanceSummary(
            workshop_id=payload.workshop_id,
            created_count=0,
            updated_count=0,
            skipped_count=0,
            total_processed=0,
            message="No students available to mark.",
        )

    bulk_payload = AttendanceBulkRequest(
        workshop_id=payload.workshop_id,
        attendance_date=payload.attendance_date,
        update_existing=True,
        records=[
            {"student_id": s_id, "attendance_status": "Present"} for s_id in target_ids
        ],
    )
    return bulk_mark_attendance(db, bulk_payload)


def list_attendance(
    db: Session,
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    search: Optional[str] = None,
    attendance_status: Optional[str] = None,
    date_filter: Optional[str] = None,
) -> List[AttendanceResponse]:
    """Retrieve attendance records joined with student and workshop metadata."""
    query = (
        db.query(Attendance)
        .join(Student, Attendance.student_id == Student.student_id)
        .join(Workshop, Attendance.workshop_id == Workshop.workshop_id)
        .options(joinedload(Attendance.student), joinedload(Attendance.workshop))
    )

    if workshop_id is not None and workshop_id > 0:
        query = query.filter(Attendance.workshop_id == workshop_id)

    if student_id is not None and student_id > 0:
        query = query.filter(Attendance.student_id == student_id)

    if attendance_status and attendance_status != "All":
        query = query.filter(Attendance.attendance_status == attendance_status)

    if date_filter:
        query = query.filter(
            or_(
                func.substr(Attendance.attendance_time, 1, 10) == date_filter,
                Workshop.workshop_date == date_filter,
            )
        )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.name.ilike(term),
                Student.usn.ilike(term),
                Workshop.title.ilike(term),
            )
        )

    records = query.order_by(Attendance.attendance_time.desc(), Attendance.attendance_id.desc()).all()
    return [serialize_attendance(rec) for rec in records]


def get_attendance_or_404(db: Session, attendance_id: int) -> Attendance:
    """Fetch an Attendance ORM record with joined relations or raise HTTP 404."""
    record = (
        db.query(Attendance)
        .options(joinedload(Attendance.student), joinedload(Attendance.workshop))
        .filter(Attendance.attendance_id == attendance_id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Attendance record with ID {attendance_id} not found.",
        )
    return record


def get_attendance(db: Session, attendance_id: int) -> AttendanceResponse:
    """Get a single serialized attendance record."""
    return serialize_attendance(get_attendance_or_404(db, attendance_id))


def update_attendance(
    db: Session, attendance_id: int, payload: AttendanceUpdate
) -> AttendanceResponse:
    """Change the Present/Absent status and refresh the timestamp."""
    record = get_attendance_or_404(db, attendance_id)
    record.attendance_status = payload.attendance_status
    date_part = payload.attendance_date or record.attendance_time[:10]
    record.attendance_time = build_timestamp(date_part)
    db.commit()
    db.refresh(record)
    return get_attendance(db, attendance_id)


def delete_attendance(db: Session, attendance_id: int) -> dict:
    """Delete an attendance entry by ID."""
    record = get_attendance_or_404(db, attendance_id)
    db.delete(record)
    db.commit()
    return {"message": f"Attendance record ID {attendance_id} deleted successfully."}
