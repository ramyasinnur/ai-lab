"""Student REST API endpoints (/students)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.schemas import StudentCreate, StudentResponse, StudentUpdate
from backend.services import student_service

router = APIRouter(prefix="/students", tags=["Students"])


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student (unique USN enforced)",
)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    return student_service.create_student(db, payload)


@router.get(
    "",
    response_model=List[StudentResponse],
    summary="List students with optional search and filters",
)
def list_students(
    search: Optional[str] = Query(default=None, description="Search by name, USN, or email"),
    department: Optional[str] = Query(default=None),
    semester: Optional[int] = Query(default=None, ge=1, le=8),
    db: Session = Depends(get_db),
):
    return student_service.list_students(
        db,
        search=search,
        department=department,
        semester=semester,
    )


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Get student by ID",
)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return student_service.get_student_or_404(db, student_id)


@router.put(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Update student details",
)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
):
    return student_service.update_student(db, student_id, payload)


@router.delete(
    "/{student_id}",
    summary="Delete a student and their attendance records",
)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    return student_service.delete_student(db, student_id)
