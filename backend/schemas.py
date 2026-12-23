"""
Pydantic v2 Validation Schemas for Workshop Attendance Recorder.

Handles strict request validation, field normalization, error messages,
and typed JSON response serialization for all REST API endpoints.
"""

from datetime import datetime
import re
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

WorkshopStatus = Literal["Upcoming", "Ongoing", "Completed"]
AttendanceStatus = Literal["Present", "Absent"]

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
PHONE_PATTERN = re.compile(r"^[0-9+\-\s]{7,15}$")
USN_PATTERN = re.compile(r"^[A-Z0-9]{4,20}$")


# =============================================================================
# WORKSHOP SCHEMAS
# =============================================================================
class WorkshopBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="Workshop title")
    description: Optional[str] = Field(default="", max_length=1500)
    speaker: str = Field(..., min_length=2, max_length=150, description="Resource person name")
    department: str = Field(..., min_length=2, max_length=100)
    workshop_date: str = Field(..., description="Date in YYYY-MM-DD format")
    start_time: str = Field(..., description="Start time in HH:MM (24-hr) format")
    end_time: str = Field(..., description="End time in HH:MM (24-hr) format")
    venue: str = Field(..., min_length=2, max_length=150)
    max_participants: int = Field(..., ge=1, le=2000)
    status: WorkshopStatus = Field(default="Upcoming")

    @field_validator("title", "speaker", "department", "venue")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> str:
        return (value or "").strip()

    @field_validator("workshop_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("workshop_date must be in YYYY-MM-DD format.")
        try:
            datetime.strptime(cleaned, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("workshop_date is not a valid calendar date.") from exc
        return cleaned

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_time(cls, value: str) -> str:
        cleaned = value.strip()
        if not TIME_PATTERN.match(cleaned):
            raise ValueError("Time must be in HH:MM (24-hour) format.")
        return cleaned


class WorkshopCreate(WorkshopBase):
    @field_validator("end_time")
    @classmethod
    def check_time_order(cls, end_time: str, info):
        start_time = info.data.get("start_time")
        if start_time and end_time <= start_time:
            raise ValueError("end_time must be after start_time.")
        return end_time


class WorkshopUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1500)
    speaker: Optional[str] = Field(default=None, min_length=2, max_length=150)
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    workshop_date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    venue: Optional[str] = Field(default=None, min_length=2, max_length=150)
    max_participants: Optional[int] = Field(default=None, ge=1, le=2000)
    status: Optional[WorkshopStatus] = None

    @field_validator("title", "speaker", "department", "venue")
    @classmethod
    def strip_if_provided(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("workshop_date")
    @classmethod
    def validate_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("workshop_date must be in YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_time(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not TIME_PATTERN.match(cleaned):
            raise ValueError("Time must be in HH:MM (24-hour) format.")
        return cleaned


class WorkshopResponse(WorkshopBase):
    workshop_id: int
    total_marked: int = 0
    present_count: int = 0
    absent_count: int = 0
    attendance_percentage: float = 0.0

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# STUDENT SCHEMAS
# =============================================================================
class StudentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    usn: str = Field(..., min_length=4, max_length=20, description="Unique University Seat Number")
    department: str = Field(..., min_length=2, max_length=100)
    semester: int = Field(..., ge=1, le=8)
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=20)

    @field_validator("name", "department")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("usn")
    @classmethod
    def normalize_usn(cls, value: str) -> str:
        cleaned = value.strip().upper().replace(" ", "")
        if not USN_PATTERN.match(cleaned):
            raise ValueError("USN must be 4-20 alphanumeric characters (e.g., 1RV23CS001).")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = value.strip()
        if not PHONE_PATTERN.match(cleaned):
            raise ValueError("Phone number must contain 7-15 digits (optional +, -, spaces).")
        digits_only = re.sub(r"\D", "", cleaned)
        if len(digits_only) < 7 or len(digits_only) > 15:
            raise ValueError("Phone number must have between 7 and 15 digits.")
        return cleaned


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    usn: Optional[str] = Field(default=None, min_length=4, max_length=20)
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)

    @field_validator("name", "department")
    @classmethod
    def strip_if_present(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("usn")
    @classmethod
    def normalize_usn(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip().upper().replace(" ", "")
        if not USN_PATTERN.match(cleaned):
            raise ValueError("USN must be 4-20 alphanumeric characters (e.g., 1RV23CS001).")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not PHONE_PATTERN.match(cleaned):
            raise ValueError("Phone number must contain 7-15 digits.")
        return cleaned


class StudentResponse(StudentBase):
    student_id: int

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# ATTENDANCE SCHEMAS
# =============================================================================
class AttendanceCreate(BaseModel):
    workshop_id: int = Field(..., ge=1)
    student_id: int = Field(..., ge=1)
    attendance_status: AttendanceStatus
    attendance_date: Optional[str] = Field(
        default=None,
        description="Optional YYYY-MM-DD date to stamp with current time",
    )

    @field_validator("attendance_date")
    @classmethod
    def validate_optional_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("attendance_date must be in YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned


class AttendanceUpdate(BaseModel):
    attendance_status: AttendanceStatus
    attendance_date: Optional[str] = None

    @field_validator("attendance_date")
    @classmethod
    def validate_optional_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("attendance_date must be in YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned


class AttendanceBulkItem(BaseModel):
    student_id: int = Field(..., ge=1)
    attendance_status: AttendanceStatus


class AttendanceBulkRequest(BaseModel):
    workshop_id: int = Field(..., ge=1)
    attendance_date: Optional[str] = None
    update_existing: bool = Field(
        default=True,
        description="If true, updates existing records; if false, skips duplicates.",
    )
    records: List[AttendanceBulkItem] = Field(..., min_length=1)

    @field_validator("attendance_date")
    @classmethod
    def validate_optional_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("attendance_date must be in YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned


class MarkAllPresentRequest(BaseModel):
    workshop_id: int = Field(..., ge=1)
    attendance_date: Optional[str] = None
    student_ids: Optional[List[int]] = Field(
        default=None,
        description="Optional subset of student IDs; defaults to all registered students.",
    )


class AttendanceResponse(BaseModel):
    attendance_id: int
    workshop_id: int
    student_id: int
    attendance_status: AttendanceStatus
    attendance_time: str
    student_name: Optional[str] = None
    usn: Optional[str] = None
    department: Optional[str] = None
    semester: Optional[int] = None
    workshop_title: Optional[str] = None
    workshop_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class BulkAttendanceSummary(BaseModel):
    workshop_id: int
    created_count: int
    updated_count: int
    skipped_count: int
    total_processed: int
    message: str


# =============================================================================
# REPORT SCHEMAS
# =============================================================================
class DashboardStats(BaseModel):
    total_workshops: int
    upcoming_workshops_count: int
    ongoing_workshops_count: int
    completed_workshops_count: int
    total_students: int
    total_attendance_records: int
    total_present: int
    total_absent: int
    overall_attendance_percentage: float
    upcoming_workshops: List[WorkshopResponse]
    recent_activities: List[AttendanceResponse]
    workshop_statistics: List[WorkshopResponse]
    department_distribution: List[dict]
    status_distribution: List[dict]


class WorkshopReport(BaseModel):
    workshop: WorkshopResponse
    total_registered_students: int
    total_records: int
    present_count: int
    absent_count: int
    unmarked_count: int
    attendance_percentage: float
    records: List[AttendanceResponse]


class StudentReport(BaseModel):
    student: StudentResponse
    total_records: int
    present_count: int
    absent_count: int
    attendance_percentage: float
    records: List[AttendanceResponse]


class DateWiseReportItem(BaseModel):
    attendance_date: str
    total_records: int
    present_count: int
    absent_count: int
    attendance_percentage: float
    workshops_count: int
