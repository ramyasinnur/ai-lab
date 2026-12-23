"""Tests for dynamic dashboard stats, percentage formula, workshop/student/date reports, CSV & PDF exports."""


def test_reports_dashboard_and_exports(client):
    # Create 2 workshops
    w1 = client.post(
        "/workshops",
        json={
            "title": "AI Workshop",
            "speaker": "Dr. A",
            "department": "CSE",
            "workshop_date": "2026-12-10",
            "start_time": "10:00",
            "end_time": "12:00",
            "venue": "Hall A",
            "max_participants": 50,
            "status": "Completed",
        },
    ).json()
    client.post(
        "/workshops",
        json={
            "title": "Cybersecurity Bootcamp",
            "speaker": "Mr. B",
            "department": "ISE",
            "workshop_date": "2026-12-30",
            "start_time": "10:00",
            "end_time": "13:00",
            "venue": "Hall B",
            "max_participants": 60,
            "status": "Upcoming",
        },
    )

    # Create 4 students
    students = []
    for i in range(1, 5):
        s = client.post(
            "/students",
            json={
                "name": f"Student {i}",
                "usn": f"1RV23CS00{i}",
                "department": "CSE" if i <= 2 else "ISE",
                "semester": 5,
                "email": f"s{i}@college.edu",
                "phone": f"987654321{i}",
            },
        ).json()
        students.append(s)

    # Mark 3 Present, 1 Absent => (3 / 4) * 100 = 75.0%
    statuses = ["Present", "Present", "Present", "Absent"]
    client.post(
        "/attendance/bulk",
        json={
            "workshop_id": w1["workshop_id"],
            "attendance_date": "2026-12-10",
            "records": [
                {"student_id": s["student_id"], "attendance_status": st}
                for s, st in zip(students, statuses)
            ],
        },
    )

    # Dashboard dynamic calculation check
    dash = client.get("/reports/dashboard").json()
    assert dash["total_workshops"] == 2
    assert dash["upcoming_workshops_count"] == 1
    assert dash["total_students"] == 4
    assert dash["total_present"] == 3
    assert dash["total_absent"] == 1
    assert dash["overall_attendance_percentage"] == 75.0

    # Workshop report check
    ws_rep = client.get(f"/reports/workshop/{w1['workshop_id']}").json()
    assert ws_rep["present_count"] == 3
    assert ws_rep["absent_count"] == 1
    assert ws_rep["attendance_percentage"] == 75.0

    # Student report check
    stu_rep = client.get(f"/reports/student/{students[0]['student_id']}").json()
    assert stu_rep["present_count"] == 1
    assert stu_rep["attendance_percentage"] == 100.0

    # Date-wise report check
    dw = client.get("/reports/date-wise").json()
    assert len(dw) == 1
    assert dw[0]["attendance_date"] == "2026-12-10"
    assert dw[0]["attendance_percentage"] == 75.0

    # CSV export check
    csv_res = client.get("/reports/export/csv", params={"workshop_id": w1["workshop_id"]})
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "1RV23CS001" in csv_res.text

    # PDF export check
    pdf_res = client.get("/reports/export/pdf", params={"workshop_id": w1["workshop_id"]})
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
