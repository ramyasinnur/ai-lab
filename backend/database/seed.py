"""
Sample data seeder for Workshop Attendance Recorder.

Populates the SQLite database with realistic college workshop, student,
and attendance records ONLY when the database is completely empty.
This ensures a great out-of-the-box demo experience while keeping all
dashboard metrics 100% dynamically computed from SQLite.
"""

from sqlalchemy.orm import Session

from backend.database.models import Attendance, Student, Workshop


def seed_database(db: Session) -> None:
    """Insert initial demo records if no workshops or students exist yet."""
    if db.query(Workshop).count() > 0 or db.query(Student).count() > 0:
        return

    workshops = [
        Workshop(
            title="AI-Assisted Full Stack Development with FastAPI",
            description="Hands-on lab covering REST APIs, Pydantic validation, SQLite ORM, and Streamlit dashboards.",
            speaker="Dr. Arvind Kulkarni",
            department="CSE",
            workshop_date="2026-12-10",
            start_time="09:30",
            end_time="13:00",
            venue="CSE Seminar Hall 1",
            max_participants=80,
            status="Completed",
        ),
        Workshop(
            title="Prompt Engineering & Generative AI Workflows",
            description="Practical techniques for building reliable LLM applications, RAG pipelines, and code assistants.",
            speaker="Prof. Meera Deshmukh",
            department="AIML",
            workshop_date="2026-12-15",
            start_time="10:00",
            end_time="13:30",
            venue="Innovation Lab 302",
            max_participants=60,
            status="Completed",
        ),
        Workshop(
            title="Git, GitHub & Modern CI/CD for Students",
            description="Branching strategies, pull requests, code reviews, automated pytest workflows, and documentation.",
            speaker="Mr. Rohan Nair",
            department="ISE",
            workshop_date="2026-12-19",
            start_time="14:00",
            end_time="16:30",
            venue="Lab Complex B-204",
            max_participants=70,
            status="Completed",
        ),
        Workshop(
            title="Cloud Fundamentals & Docker Containers",
            description="Deploying Python web apps using Dockerfiles, containers, and cloud-native best practices.",
            speaker="Ms. Kavya Srinivasan",
            department="CSE",
            workshop_date="2026-12-23",
            start_time="10:00",
            end_time="13:00",
            venue="Main Auditorium",
            max_participants=120,
            status="Ongoing",
        ),
        Workshop(
            title="Embedded AI & IoT Edge Computing",
            description="Connecting sensors to lightweight ML models on Raspberry Pi and ESP32 boards.",
            speaker="Dr. Suresh Hegde",
            department="ECE",
            workshop_date="2026-12-28",
            start_time="09:30",
            end_time="12:30",
            venue="ECE Makerspace",
            max_participants=50,
            status="Upcoming",
        ),
        Workshop(
            title="Cybersecurity Essentials & OWASP Top 10",
            description="Securing web APIs against SQL injection, broken auth, XSS, and misconfigurations.",
            speaker="Mr. Karthik Bhat",
            department="CSE",
            workshop_date="2027-01-05",
            start_time="11:00",
            end_time="14:00",
            venue="Placement Seminar Hall",
            max_participants=90,
            status="Upcoming",
        ),
    ]
    db.add_all(workshops)
    db.flush()

    students = [
        Student(name="Aarav Sharma", usn="1RV23CS001", department="CSE", semester=5, email="aarav.sharma@college.edu", phone="9876543210"),
        Student(name="Ananya Rao", usn="1RV23CS004", department="CSE", semester=5, email="ananya.rao@college.edu", phone="9845123456"),
        Student(name="Diya Patel", usn="1RV23CS012", department="CSE", semester=5, email="diya.patel@college.edu", phone="9900112233"),
        Student(name="Vikram Joshi", usn="1RV23CS019", department="CSE", semester=5, email="vikram.joshi@college.edu", phone="9741234567"),
        Student(name="Sneha Kulkarni", usn="1RV23CS027", department="CSE", semester=7, email="sneha.k@college.edu", phone="9880123450"),
        Student(name="Rohan Gowda", usn="1RV23CS033", department="CSE", semester=3, email="rohan.gowda@college.edu", phone="9611223344"),
        Student(name="Ishita Verma", usn="1RV23IS005", department="ISE", semester=5, email="ishita.verma@college.edu", phone="9988776655"),
        Student(name="Nikhil Shetty", usn="1RV23IS014", department="ISE", semester=5, email="nikhil.shetty@college.edu", phone="9844556677"),
        Student(name="Priya Menon", usn="1RV23IS022", department="ISE", semester=7, email="priya.menon@college.edu", phone="9739887766"),
        Student(name="Siddharth Nair", usn="1RV23AI003", department="AIML", semester=5, email="siddharth.n@college.edu", phone="9916554433"),
        Student(name="Tanvi Desai", usn="1RV23AI009", department="AIML", semester=5, email="tanvi.desai@college.edu", phone="9886332211"),
        Student(name="Arjun Hegde", usn="1RV23AI017", department="AIML", semester=3, email="arjun.hegde@college.edu", phone="9632114455"),
        Student(name="Meghana Iyer", usn="1RV23EC008", department="ECE", semester=5, email="meghana.iyer@college.edu", phone="9740998877"),
        Student(name="Kiran Kumar", usn="1RV23EC015", department="ECE", semester=7, email="kiran.kumar@college.edu", phone="9945667788"),
        Student(name="Harshita Reddy", usn="1RV23CS041", department="CSE", semester=3, email="harshita.r@college.edu", phone="9845001122"),
    ]
    db.add_all(students)
    db.flush()

    # Create varied attendance patterns for the first 4 workshops
    attendance_plan = {
        0: (  # AI-Assisted Full Stack (Completed) — 13 Present, 2 Absent
            "2026-12-10 09:38:",
            ["Present", "Present", "Present", "Absent", "Present", "Present", "Present", "Present", "Present", "Present", "Present", "Absent", "Present", "Present", "Present"],
        ),
        1: (  # Prompt Engineering (Completed) — 11 Present, 4 Absent
            "2026-12-15 10:09:",
            ["Present", "Present", "Absent", "Present", "Present", "Absent", "Present", "Present", "Absent", "Present", "Present", "Present", "Absent", "Present", "Present"],
        ),
        2: (  # Git & GitHub (Completed) — 12 Present, 3 Absent
            "2026-12-19 14:06:",
            ["Present", "Present", "Present", "Present", "Absent", "Present", "Present", "Absent", "Present", "Present", "Absent", "Present", "Present", "Present", "Present"],
        ),
        3: (  # Cloud & Docker (Ongoing) — partial attendance marked (10 students)
            "2026-12-23 10:12:",
            ["Present", "Present", "Present", "Absent", "Present", "Present", "Present", "Absent", "Present", "Present"],
        ),
    }

    records = []
    for w_idx, (time_prefix, statuses) in attendance_plan.items():
        workshop = workshops[w_idx]
        for s_idx, status in enumerate(statuses):
            student = students[s_idx]
            seconds = f"{(s_idx * 4 + 10) % 60:02d}"
            records.append(
                Attendance(
                    workshop_id=workshop.workshop_id,
                    student_id=student.student_id,
                    attendance_status=status,
                    attendance_time=f"{time_prefix}{seconds}",
                )
            )

    db.add_all(records)
    db.commit()
