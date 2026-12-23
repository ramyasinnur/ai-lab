"""Reports & Analytics REST API endpoints (/reports)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.schemas import (
    DashboardStats,
    DateWiseReportItem,
    StudentReport,
    WorkshopReport,
)
from backend.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


@router.get(
    "/dashboard",
    response_model=DashboardStats,
    summary="Get live dashboard KPIs, upcoming workshops, activity feed, and chart data",
)
def dashboard_report(db: Session = Depends(get_db)):
    return report_service.get_dashboard_stats(db)


@router.get(
    "/workshop/{workshop_id}",
    response_model=WorkshopReport,
    summary="Get detailed attendance report for a workshop",
)
def workshop_report(workshop_id: int, db: Session = Depends(get_db)):
    return report_service.get_workshop_report(db, workshop_id)


@router.get(
    "/student/{student_id}",
    response_model=StudentReport,
    summary="Get attendance history report for a student",
)
def student_report(student_id: int, db: Session = Depends(get_db)):
    return report_service.get_student_report(db, student_id)


@router.get(
    "/date-wise",
    response_model=List[DateWiseReportItem],
    summary="Get date-wise attendance summary",
)
def date_wise_report(db: Session = Depends(get_db)):
    return report_service.get_date_wise_report(db)


@router.get(
    "/export/csv",
    summary="Download attendance report as CSV",
)
def export_csv(
    workshop_id: Optional[int] = Query(default=None, ge=1),
    student_id: Optional[int] = Query(default=None, ge=1),
    date_filter: Optional[str] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    csv_bytes = report_service.generate_attendance_csv(
        db, workshop_id=workshop_id, student_id=student_id, date_filter=date_filter
    )
    filename = "workshop_attendance_report.csv"
    if workshop_id:
        filename = f"workshop_{workshop_id}_attendance.csv"
    elif student_id:
        filename = f"student_{student_id}_attendance.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/export/pdf",
    summary="Download attendance report as formatted PDF",
)
def export_pdf(
    workshop_id: Optional[int] = Query(default=None, ge=1),
    student_id: Optional[int] = Query(default=None, ge=1),
    date_filter: Optional[str] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    pdf_bytes = report_service.generate_attendance_pdf(
        db, workshop_id=workshop_id, student_id=student_id, date_filter=date_filter
    )
    filename = "workshop_attendance_report.pdf"
    if workshop_id:
        filename = f"workshop_{workshop_id}_attendance.pdf"
    elif student_id:
        filename = f"student_{student_id}_attendance.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
