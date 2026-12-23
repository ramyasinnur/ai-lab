"""Workshop REST API endpoints (/workshops)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.schemas import WorkshopCreate, WorkshopResponse, WorkshopUpdate
from backend.services import workshop_service

router = APIRouter(prefix="/workshops", tags=["Workshops"])


@router.post(
    "",
    response_model=WorkshopResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workshop",
)
def create_workshop(payload: WorkshopCreate, db: Session = Depends(get_db)):
    return workshop_service.create_workshop(db, payload)


@router.get(
    "",
    response_model=List[WorkshopResponse],
    summary="List workshops with optional search and filters",
)
def list_workshops(
    search: Optional[str] = Query(default=None, description="Search title, speaker, venue, or description"),
    department: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    workshop_date: Optional[str] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    return workshop_service.list_workshops(
        db,
        search=search,
        department=department,
        status_filter=status_filter,
        workshop_date=workshop_date,
    )


@router.get(
    "/{workshop_id}",
    response_model=WorkshopResponse,
    summary="Get workshop by ID",
)
def get_workshop(workshop_id: int, db: Session = Depends(get_db)):
    return workshop_service.get_workshop(db, workshop_id)


@router.put(
    "/{workshop_id}",
    response_model=WorkshopResponse,
    summary="Update workshop details",
)
def update_workshop(
    workshop_id: int,
    payload: WorkshopUpdate,
    db: Session = Depends(get_db),
):
    return workshop_service.update_workshop(db, workshop_id, payload)


@router.delete(
    "/{workshop_id}",
    summary="Delete a workshop and its attendance records",
)
def delete_workshop(workshop_id: int, db: Session = Depends(get_db)):
    return workshop_service.delete_workshop(db, workshop_id)
