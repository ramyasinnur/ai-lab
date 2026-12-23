"""Tests for Attendance marking, duplicate prevention, bulk actions, mark all present, and editing."""


def _seed_ws_and_students(client):
    ws = client.post(
        "/workshops",
        json={
            "title": "Cloud & Docker Lab",
            "description": "Container basics",
            "speaker": "Ms. Kavya",
            "department": "CSE",
            "workshop_date": "2026-12-23",
            "start_time": "09:30",
            "end_time": "12:30",
            "venue": "Lab 1",
            "max_participants": 60,
            "status": "Ongoing",
        },
    ).json()

    s1 = client.post(
        "/students",
        json={
            "name": "Aarav Sharma",
            "usn": "1RV23CS001",
            "department": "CSE",
            "semester": 5,
            "email": "aarav@college.edu",
            "phone": "9876543210",
        },
    ).json()

    s2 = client.post(
        "/students",
        json={
            "name": "Diya Patel",
            "usn": "1RV23CS002",
            "department": "CSE",
            "semester": 5,
            "email": "diya@college.edu",
            "phone": "9876543211",
        },
    ).json()

    return ws, s1, s2


def test_mark_attendance_and_duplicate_prevention(client):
    ws, s1, _ = _seed_ws_and_students(client)

    res = client.post(
        "/attendance",
        json={
            "workshop_id": ws["workshop_id"],
            "student_id": s1["student_id"],
            "attendance_status": "Present",
            "attendance_date": "2026-12-23",
        },
    )
    assert res.status_code == 201
    record = res.json()
    assert record["attendance_status"] == "Present"
    assert record["attendance_time"].startswith("2026-12-23")

    # Duplicate entry MUST fail with HTTP 409
    dup = client.post(
        "/attendance",
        json={
            "workshop_id": ws["workshop_id"],
            "student_id": s1["student_id"],
            "attendance_status": "Absent",
        },
    )
    assert dup.status_code == 409


def test_edit_filter_and_delete_attendance(client):
    ws, s1, s2 = _seed_ws_and_students(client)

    r1 = client.post(
        "/attendance",
        json={"workshop_id": ws["workshop_id"], "student_id": s1["student_id"], "attendance_status": "Present"},
    ).json()
    client.post(
        "/attendance",
        json={"workshop_id": ws["workshop_id"], "student_id": s2["student_id"], "attendance_status": "Absent"},
    )

    # Filter by status
    assert len(client.get("/attendance", params={"status": "Present"}).json()) == 1
    assert len(client.get("/attendance", params={"status": "Absent"}).json()) == 1

    # Search by USN
    assert len(client.get("/attendance", params={"search": "1RV23CS002"}).json()) == 1

    # Update status from Present to Absent
    upd = client.put(f"/attendance/{r1['attendance_id']}", json={"attendance_status": "Absent"})
    assert upd.status_code == 200
    assert upd.json()["attendance_status"] == "Absent"

    # Delete record
    assert client.delete(f"/attendance/{r1['attendance_id']}").status_code == 200
    assert client.get(f"/attendance/{r1['attendance_id']}").status_code == 404


def test_bulk_mark_and_mark_all_present(client):
    ws, s1, s2 = _seed_ws_and_students(client)

    bulk = client.post(
        "/attendance/bulk",
        json={
            "workshop_id": ws["workshop_id"],
            "attendance_date": "2026-12-23",
            "update_existing": True,
            "records": [
                {"student_id": s1["student_id"], "attendance_status": "Present"},
                {"student_id": s2["student_id"], "attendance_status": "Absent"},
            ],
        },
    )
    assert bulk.status_code == 200
    assert bulk.json()["created_count"] == 2

    # Mark all present updates s2 from Absent -> Present and keeps s1 skipped/unchanged
    all_p = client.post(
        "/attendance/mark-all-present",
        json={"workshop_id": ws["workshop_id"], "attendance_date": "2026-12-23"},
    )
    assert all_p.status_code == 200
    assert all_p.json()["updated_count"] == 1
    assert all_p.json()["skipped_count"] == 1

    records = client.get("/attendance", params={"workshop_id": ws["workshop_id"]}).json()
    assert all(r["attendance_status"] == "Present" for r in records)


def test_invalid_foreign_keys_rejected(client):
    res = client.post(
        "/attendance",
        json={"workshop_id": 999, "student_id": 999, "attendance_status": "Present"},
    )
    assert res.status_code == 404
