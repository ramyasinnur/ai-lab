"""
Student Service — Business logic and database operations for students.

Enforces unique USN constraints both at the application layer (friendly 409
error response) and at the SQLite database layer (UNIQUE constraint).
"""

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database.models import Student
from backend.schemas import StudentCreate, StudentUpdate


def create_student(db: Session, payload: StudentCreate) -> Student:
    """Register a new student while preventing duplicate USNs."""
    existing = db.query(Student).filter(Student.usn == payload.usn).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with USN '{payload.usn}' is already registered.",
        )

    student = Student(**payload.model_dump())
    db.add(student)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with USN '{payload.usn}' is already registered.",
        ) from exc
    db.refresh(student)
    return student


def list_students(
    db: Session,
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = None,
) -> List[Student]:
    """List students with optional name/USN search and department/semester filters."""
    query = db.query(Student)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.name.ilike(term),
                Student.usn.ilike(term),
                Student.email.ilike(term),
            )
        )

    if department and department != "All":
        query = query.filter(Student.department == department)

    if semester is not None and semester > 0:
        query = query.filter(Student.semester == semester)

    return query.order_by(Student.usn.asc()).all()


def get_student_or_404(db: Session, student_id: int) -> Student:
    """Fetch a Student ORM object or raise HTTP 404."""
    student = db.query(Student).filter(Student.student_id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID {student_id} not found.",
        )
    return student


def update_student(db: Session, student_id: int, payload: StudentUpdate) -> Student:
    """Update a student record while ensuring USN stays unique."""
    student = get_student_or_404(db, student_id)
    update_data = payload.model_dump(exclude_unset=True)

    if "usn" in update_data and update_data["usn"] != student.usn:
        duplicate = (
            db.query(Student)
            .filter(Student.usn == update_data["usn"], Student.student_id != student_id)
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Another student is already registered with USN '{update_data['usn']}'.",
            )

    for key, value in update_data.items():
        setattr(student, key, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate USN detected. Please provide a unique USN.",
        ) from exc
    db.refresh(student)
    return student


def delete_student(db: Session, student_id: int) -> dict:
    """Delete a student and cascade-delete their attendance history."""
    student = get_student_or_404(db, student_id)
    name = student.name
    usn = student.usn
    db.delete(student)
    db.commit()
    return {"message": f"Student '{name}' ({usn}) deleted successfully."}
