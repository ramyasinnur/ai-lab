"""
Report & Analytics Service — Computes live dashboard KPIs, workshop reports,
student reports, date-wise summaries, CSV exports, and styled PDF exports.
"""

import csv
from collections import defaultdict
from datetime import datetime
import io
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload

from backend.database.models import Attendance, Student, Workshop
from backend.schemas import (
    DashboardStats,
    DateWiseReportItem,
    StudentReport,
    StudentResponse,
    WorkshopReport,
)
from backend.services.attendance_service import list_attendance, serialize_attendance
from backend.services.student_service import get_student_or_404
from backend.services.workshop_service import (
    calculate_percentage,
    enrich_workshop,
    get_workshop_or_404,
)


def get_dashboard_stats(db: Session) -> DashboardStats:
    """Calculate every dashboard KPI dynamically from SQLite."""
    all_workshops = (
        db.query(Workshop)
        .order_by(Workshop.workshop_date.asc(), Workshop.workshop_id.desc())
        .all()
    )
    enriched_workshops = [enrich_workshop(db, w) for w in all_workshops]

    total_workshops = len(enriched_workshops)
    upcoming_list = [w for w in enriched_workshops if w.status == "Upcoming"]
    ongoing_count = sum(1 for w in enriched_workshops if w.status == "Ongoing")
    completed_count = sum(1 for w in enriched_workshops if w.status == "Completed")

    total_students = db.query(Student).count()

    all_attendance = (
        db.query(Attendance)
        .options(joinedload(Attendance.student), joinedload(Attendance.workshop))
        .order_by(Attendance.attendance_time.desc(), Attendance.attendance_id.desc())
        .all()
    )
    total_records = len(all_attendance)
    total_present = sum(1 for a in all_attendance if a.attendance_status == "Present")
    total_absent = total_records - total_present
    overall_pct = calculate_percentage(total_present, total_records)

    recent_activities = [serialize_attendance(rec) for rec in all_attendance[:10]]

    # Department-wise attendance breakdown
    dept_buckets = defaultdict(lambda: {"present": 0, "absent": 0})
    for rec in all_attendance:
        dept = rec.student.department if rec.student else "Unknown"
        if rec.attendance_status == "Present":
            dept_buckets[dept]["present"] += 1
        else:
            dept_buckets[dept]["absent"] += 1

    department_distribution = []
    for dept, counts in sorted(dept_buckets.items()):
        total = counts["present"] + counts["absent"]
        department_distribution.append(
            {
                "department": dept,
                "present": counts["present"],
                "absent": counts["absent"],
                "total": total,
                "attendance_percentage": calculate_percentage(counts["present"], total),
            }
        )

    status_distribution = [
        {"status": "Upcoming", "count": len(upcoming_list)},
        {"status": "Ongoing", "count": ongoing_count},
        {"status": "Completed", "count": completed_count},
    ]

    return DashboardStats(
        total_workshops=total_workshops,
        upcoming_workshops_count=len(upcoming_list),
        ongoing_workshops_count=ongoing_count,
        completed_workshops_count=completed_count,
        total_students=total_students,
        total_attendance_records=total_records,
        total_present=total_present,
        total_absent=total_absent,
        overall_attendance_percentage=overall_pct,
        upcoming_workshops=upcoming_list[:6],
        recent_activities=recent_activities,
        workshop_statistics=enriched_workshops,
        department_distribution=department_distribution,
        status_distribution=status_distribution,
    )


def get_workshop_report(db: Session, workshop_id: int) -> WorkshopReport:
    """Generate a complete attendance report for a specific workshop."""
    workshop = get_workshop_or_404(db, workshop_id)
    enriched = enrich_workshop(db, workshop)
    records = list_attendance(db, workshop_id=workshop_id)
    total_students = db.query(Student).count()

    present_count = sum(1 for r in records if r.attendance_status == "Present")
    absent_count = sum(1 for r in records if r.attendance_status == "Absent")
    total_records = len(records)
    unmarked_count = max(0, total_students - total_records)

    return WorkshopReport(
        workshop=enriched,
        total_registered_students=total_students,
        total_records=total_records,
        present_count=present_count,
        absent_count=absent_count,
        unmarked_count=unmarked_count,
        attendance_percentage=calculate_percentage(present_count, total_records),
        records=records,
    )


def get_student_report(db: Session, student_id: int) -> StudentReport:
    """Generate a complete attendance history report for a specific student."""
    student = get_student_or_404(db, student_id)
    records = list_attendance(db, student_id=student_id)

    present_count = sum(1 for r in records if r.attendance_status == "Present")
    absent_count = sum(1 for r in records if r.attendance_status == "Absent")
    total_records = len(records)

    return StudentReport(
        student=StudentResponse.model_validate(student),
        total_records=total_records,
        present_count=present_count,
        absent_count=absent_count,
        attendance_percentage=calculate_percentage(present_count, total_records),
        records=records,
    )


def get_date_wise_report(db: Session) -> List[DateWiseReportItem]:
    """Aggregate attendance counts and percentages grouped by attendance date."""
    records = (
        db.query(Attendance)
        .options(joinedload(Attendance.workshop))
        .all()
    )
    buckets = defaultdict(lambda: {"present": 0, "absent": 0, "workshops": set()})

    for rec in records:
        att_date = rec.attendance_time[:10] if rec.attendance_time else "Unknown"
        if rec.attendance_status == "Present":
            buckets[att_date]["present"] += 1
        else:
            buckets[att_date]["absent"] += 1
        buckets[att_date]["workshops"].add(rec.workshop_id)

    results = []
    for att_date, data in sorted(buckets.items(), reverse=True):
        total = data["present"] + data["absent"]
        results.append(
            DateWiseReportItem(
                attendance_date=att_date,
                total_records=total,
                present_count=data["present"],
                absent_count=data["absent"],
                attendance_percentage=calculate_percentage(data["present"], total),
                workshops_count=len(data["workshops"]),
            )
        )
    return results


def generate_attendance_csv(
    db: Session,
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    date_filter: Optional[str] = None,
) -> bytes:
    """Export filtered attendance records as UTF-8 CSV bytes."""
    records = list_attendance(
        db,
        workshop_id=workshop_id,
        student_id=student_id,
        date_filter=date_filter,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Sl. No.",
            "Attendance ID",
            "Workshop Title",
            "Workshop Date",
            "Student Name",
            "USN",
            "Department",
            "Semester",
            "Status",
            "Attendance Time",
        ]
    )
    for idx, rec in enumerate(records, start=1):
        writer.writerow(
            [
                idx,
                rec.attendance_id,
                rec.workshop_title or "",
                rec.workshop_date or "",
                rec.student_name or "",
                rec.usn or "",
                rec.department or "",
                rec.semester or "",
                rec.attendance_status,
                rec.attendance_time,
            ]
        )

    return output.getvalue().encode("utf-8-sig")


def generate_attendance_pdf(
    db: Session,
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    date_filter: Optional[str] = None,
) -> bytes:
    """Generate a professionally styled PDF attendance report using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    records = list_attendance(
        db,
        workshop_id=workshop_id,
        student_id=student_id,
        date_filter=date_filter,
    )
    present_count = sum(1 for r in records if r.attendance_status == "Present")
    absent_count = sum(1 for r in records if r.attendance_status == "Absent")
    total_count = len(records)
    pct = calculate_percentage(present_count, total_count)

    subtitle_parts = ["Scope: All Attendance Records"]
    if workshop_id:
        ws = get_workshop_or_404(db, workshop_id)
        subtitle_parts = [f"Workshop: {ws.title} ({ws.workshop_date})"]
    elif student_id:
        st = get_student_or_404(db, student_id)
        subtitle_parts = [f"Student: {st.name} ({st.usn}) — {st.department}, Sem {st.semester}"]
    if date_filter:
        subtitle_parts.append(f"Date Filter: {date_filter}")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=1.2 * cm,
        leftMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
        title="Workshop Attendance Report",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")
    violet = colors.HexColor("#6C5CE7")
    slate = colors.HexColor("#475569")

    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=navy,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "SubStyle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=slate,
        spaceAfter=10,
    )

    elements = [
        Paragraph("WORKSHOP ATTENDANCE RECORDER — Official Report", title_style),
        Paragraph(
            f"{' | '.join(subtitle_parts)}  •  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            sub_style,
        ),
    ]

    summary_table = Table(
        [
            ["Total Records", "Present", "Absent", "Attendance Percentage"],
            [str(total_count), str(present_count), str(absent_count), f"{pct:.2f}%"],
        ],
        colWidths=[6.5 * cm, 6.5 * cm, 6.5 * cm, 7.0 * cm],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), violet),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9.5),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F5F3FF")),
                ("TEXTCOLOR", (0, 1), (-1, 1), navy),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 13),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDD6FE")),
            ]
        )
    )
    elements.extend([summary_table, Spacer(1, 0.5 * cm)])

    table_data = [
        ["Sl.", "Student Name", "USN", "Dept", "Sem", "Workshop", "Status", "Attendance Time"]
    ]
    for idx, rec in enumerate(records, start=1):
        ws_title = (rec.workshop_title or "")[:38]
        table_data.append(
            [
                str(idx),
                (rec.student_name or "")[:24],
                rec.usn or "",
                rec.department or "",
                str(rec.semester or ""),
                ws_title,
                rec.attendance_status,
                rec.attendance_time,
            ]
        )

    if len(table_data) == 1:
        table_data.append(["-", "No attendance records found", "-", "-", "-", "-", "-", "-"])

    detail_table = Table(
        table_data,
        colWidths=[1.1 * cm, 4.5 * cm, 3.0 * cm, 1.8 * cm, 1.3 * cm, 7.6 * cm, 2.4 * cm, 4.8 * cm],
        repeatRows=1,
    )

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (3, 0), (4, -1), "CENTER"),
        ("ALIGN", (6, 0), (6, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
    ]

    for row_idx, rec in enumerate(records, start=1):
        if rec.attendance_status == "Present":
            style_cmds.append(("TEXTCOLOR", (6, row_idx), (6, row_idx), colors.HexColor("#166534")))
            style_cmds.append(("FONTNAME", (6, row_idx), (6, row_idx), "Helvetica-Bold"))
        else:
            style_cmds.append(("TEXTCOLOR", (6, row_idx), (6, row_idx), colors.HexColor("#991B1B")))
            style_cmds.append(("FONTNAME", (6, row_idx), (6, row_idx), "Helvetica-Bold"))

    detail_table.setStyle(TableStyle(style_cmds))
    elements.append(detail_table)

    doc.build(elements)
    return buffer.getvalue()
