"""
Workshop Service — Business logic and database operations for workshops.
"""

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database.models import Attendance, Workshop
from backend.schemas import WorkshopCreate, WorkshopResponse, WorkshopUpdate


def calculate_percentage(present_count: int, total_records: int) -> float:
    """Compute attendance percentage safely: (Present / Total) * 100."""
    if total_records <= 0:
        return 0.0
    return round((present_count / total_records) * 100.0, 2)


def enrich_workshop(db: Session, workshop: Workshop) -> WorkshopResponse:
    """Attach live attendance totals and percentage to a Workshop ORM object."""
    records = (
        db.query(Attendance.attendance_status)
        .filter(Attendance.workshop_id == workshop.workshop_id)
        .all()
    )
    total_marked = len(records)
    present_count = sum(1 for (s,) in records if s == "Present")
    absent_count = total_marked - present_count

    return WorkshopResponse(
        workshop_id=workshop.workshop_id,
        title=workshop.title,
        description=workshop.description or "",
        speaker=workshop.speaker,
        department=workshop.department,
        workshop_date=workshop.workshop_date,
        start_time=workshop.start_time,
        end_time=workshop.end_time,
        venue=workshop.venue,
        max_participants=workshop.max_participants,
        status=workshop.status,
        total_marked=total_marked,
        present_count=present_count,
        absent_count=absent_count,
        attendance_percentage=calculate_percentage(present_count, total_marked),
    )


def create_workshop(db: Session, payload: WorkshopCreate) -> WorkshopResponse:
    """Create and persist a new workshop."""
    workshop = Workshop(**payload.model_dump())
    db.add(workshop)
    db.commit()
    db.refresh(workshop)
    return enrich_workshop(db, workshop)


def list_workshops(
    db: Session,
    search: Optional[str] = None,
    department: Optional[str] = None,
    status_filter: Optional[str] = None,
    workshop_date: Optional[str] = None,
) -> List[WorkshopResponse]:
    """List workshops with optional search and multi-field filtering."""
    query = db.query(Workshop)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Workshop.title.ilike(term),
                Workshop.speaker.ilike(term),
                Workshop.venue.ilike(term),
                Workshop.description.ilike(term),
            )
        )

    if department and department != "All":
        query = query.filter(Workshop.department == department)

    if status_filter and status_filter != "All":
        query = query.filter(Workshop.status == status_filter)

    if workshop_date:
        query = query.filter(Workshop.workshop_date == workshop_date)

    workshops = query.order_by(Workshop.workshop_date.desc(), Workshop.workshop_id.desc()).all()
    return [enrich_workshop(db, w) for w in workshops]


def get_workshop_or_404(db: Session, workshop_id: int) -> Workshop:
    """Fetch a Workshop ORM object or raise HTTP 404."""
    workshop = db.query(Workshop).filter(Workshop.workshop_id == workshop_id).first()
    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workshop with ID {workshop_id} not found.",
        )
    return workshop


def get_workshop(db: Session, workshop_id: int) -> WorkshopResponse:
    """Get a single workshop enriched with attendance stats."""
    return enrich_workshop(db, get_workshop_or_404(db, workshop_id))


def update_workshop(
    db: Session, workshop_id: int, payload: WorkshopUpdate
) -> WorkshopResponse:
    """Update an existing workshop's fields with time-order validation."""
    workshop = get_workshop_or_404(db, workshop_id)
    update_data = payload.model_dump(exclude_unset=True)

    new_start = update_data.get("start_time", workshop.start_time)
    new_end = update_data.get("end_time", workshop.end_time)
    if new_end <= new_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_time must be after start_time.",
        )

    for key, value in update_data.items():
        setattr(workshop, key, value)

    db.commit()
    db.refresh(workshop)
    return enrich_workshop(db, workshop)


def delete_workshop(db: Session, workshop_id: int) -> dict:
    """Delete a workshop and cascade-delete its attendance records."""
    workshop = get_workshop_or_404(db, workshop_id)
    title = workshop.title
    db.delete(workshop)
    db.commit()
    return {"message": f"Workshop '{title}' (ID {workshop_id}) deleted successfully."}
