"""
SQLAlchemy ORM Models for Workshop Attendance Recorder.

Defines three relational tables:
1. workshops  (Primary key: workshop_id)
2. students   (Primary key: student_id, Unique: usn)
3. attendance (Primary key: attendance_id, Foreign keys: workshop_id, student_id,
               Unique constraint: workshop_id + student_id)
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.database.database import Base


class Workshop(Base):
    """Represents a college workshop / seminar / hands-on lab session."""

    __tablename__ = "workshops"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Upcoming', 'Ongoing', 'Completed')",
            name="ck_workshop_status",
        ),
        CheckConstraint(
            "max_participants > 0",
            name="ck_workshop_max_participants_positive",
        ),
    )

    workshop_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True, default="")
    speaker = Column(String(150), nullable=False)
    department = Column(String(100), nullable=False, index=True)
    workshop_date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    start_time = Column(String(10), nullable=False)  # HH:MM
    end_time = Column(String(10), nullable=False)  # HH:MM
    venue = Column(String(150), nullable=False)
    max_participants = Column(Integer, nullable=False, default=60)
    status = Column(String(20), nullable=False, default="Upcoming", index=True)

    # Relationships — deleting a workshop cascades to its attendance records
    attendance_records = relationship(
        "Attendance",
        back_populates="workshop",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Student(Base):
    """Represents a registered student who can attend workshops."""

    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "semester >= 1 AND semester <= 8",
            name="ck_student_semester_range",
        ),
    )

    student_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    usn = Column(String(30), nullable=False, unique=True, index=True)
    department = Column(String(100), nullable=False, index=True)
    semester = Column(Integer, nullable=False, index=True)
    email = Column(String(150), nullable=False)
    phone = Column(String(20), nullable=False)

    # Relationships — deleting a student cascades to their attendance records
    attendance_records = relationship(
        "Attendance",
        back_populates="student",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Attendance(Base):
    """Links a student to a workshop with their attendance status and timestamp."""

    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint(
            "workshop_id",
            "student_id",
            name="uq_attendance_workshop_student",
        ),
        CheckConstraint(
            "attendance_status IN ('Present', 'Absent')",
            name="ck_attendance_status",
        ),
    )

    attendance_id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    workshop_id = Column(
        Integer,
        ForeignKey("workshops.workshop_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id = Column(
        Integer,
        ForeignKey("students.student_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attendance_status = Column(String(10), nullable=False, index=True)
    attendance_time = Column(String(25), nullable=False)  # YYYY-MM-DD HH:MM:SS

    workshop = relationship("Workshop", back_populates="attendance_records")
    student = relationship("Student", back_populates="attendance_records")
