"""Attendance REST API endpoints (/attendance)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.schemas import (
    AttendanceBulkRequest,
    AttendanceCreate,
    AttendanceResponse,
    AttendanceUpdate,
    BulkAttendanceSummary,
    MarkAllPresentRequest,
)
from backend.services import attendance_service

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post(
    "",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Mark attendance for a single student (prevents duplicates)",
)
def mark_attendance(payload: AttendanceCreate, db: Session = Depends(get_db)):
    return attendance_service.mark_attendance(db, payload)


@router.post(
    "/bulk",
    response_model=BulkAttendanceSummary,
    summary="Bulk mark or update attendance for multiple students",
)
def bulk_mark_attendance(payload: AttendanceBulkRequest, db: Session = Depends(get_db)):
    return attendance_service.bulk_mark_attendance(db, payload)


@router.post(
    "/mark-all-present",
    response_model=BulkAttendanceSummary,
    summary="Mark all registered (or specified) students Present for a workshop",
)
def mark_all_present(payload: MarkAllPresentRequest, db: Session = Depends(get_db)):
    return attendance_service.mark_all_present(db, payload)


@router.get(
    "",
    response_model=List[AttendanceResponse],
    summary="List attendance records with filters",
)
def list_attendance(
    workshop_id: Optional[int] = Query(default=None, ge=1),
    student_id: Optional[int] = Query(default=None, ge=1),
    search: Optional[str] = Query(default=None, description="Search student name, USN, or workshop title"),
    attendance_status: Optional[str] = Query(default=None, alias="status"),
    date_filter: Optional[str] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    return attendance_service.list_attendance(
        db,
        workshop_id=workshop_id,
        student_id=student_id,
        search=search,
        attendance_status=attendance_status,
        date_filter=date_filter,
    )


@router.get(
    "/{attendance_id}",
    response_model=AttendanceResponse,
    summary="Get an attendance record by ID",
)
def get_attendance(attendance_id: int, db: Session = Depends(get_db)):
    return attendance_service.get_attendance(db, attendance_id)


@router.put(
    "/{attendance_id}",
    response_model=AttendanceResponse,
    summary="Update attendance status (Present / Absent)",
)
def update_attendance(
    attendance_id: int,
    payload: AttendanceUpdate,
    db: Session = Depends(get_db),
):
    return attendance_service.update_attendance(db, attendance_id, payload)


@router.delete(
    "/{attendance_id}",
    summary="Delete an attendance record",
)
def delete_attendance(attendance_id: int, db: Session = Depends(get_db)):
    return attendance_service.delete_attendance(db, attendance_id)
