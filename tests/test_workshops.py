"""Tests for Workshop CRUD, search/filter, and validation."""


SAMPLE_WORKSHOP = {
    "title": "FastAPI Mastery Lab",
    "description": "Hands-on REST API development",
    "speaker": "Dr. Arvind Kulkarni",
    "department": "CSE",
    "workshop_date": "2026-12-25",
    "start_time": "10:00",
    "end_time": "13:00",
    "venue": "Seminar Hall 1",
    "max_participants": 80,
    "status": "Upcoming",
}


def test_workshop_crud_lifecycle(client):
    # Create
    res = client.post("/workshops", json=SAMPLE_WORKSHOP)
    assert res.status_code == 201
    ws = res.json()
    wid = ws["workshop_id"]
    assert ws["title"] == "FastAPI Mastery Lab"
    assert ws["attendance_percentage"] == 0.0

    # Read single
    get_res = client.get(f"/workshops/{wid}")
    assert get_res.status_code == 200
    assert get_res.json()["speaker"] == "Dr. Arvind Kulkarni"

    # Update
    upd_res = client.put(
        f"/workshops/{wid}",
        json={"status": "Ongoing", "venue": "Main Auditorium"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["status"] == "Ongoing"
    assert upd_res.json()["venue"] == "Main Auditorium"

    # Delete
    del_res = client.delete(f"/workshops/{wid}")
    assert del_res.status_code == 200

    # Confirm 404 after delete
    assert client.get(f"/workshops/{wid}").status_code == 404


def test_workshop_search_and_filter(client):
    client.post("/workshops", json=SAMPLE_WORKSHOP)
    client.post(
        "/workshops",
        json={
            **SAMPLE_WORKSHOP,
            "title": "IoT Edge Computing",
            "speaker": "Dr. Suresh Hegde",
            "department": "ECE",
            "workshop_date": "2026-12-30",
            "status": "Completed",
        },
    )

    assert len(client.get("/workshops", params={"search": "IoT"}).json()) == 1
    assert len(client.get("/workshops", params={"department": "CSE"}).json()) == 1
    assert len(client.get("/workshops", params={"status": "Completed"}).json()) == 1
    assert len(client.get("/workshops", params={"date": "2026-12-25"}).json()) == 1


def test_workshop_invalid_inputs(client):
    # end_time before start_time
    bad_time = {**SAMPLE_WORKSHOP, "start_time": "14:00", "end_time": "12:00"}
    assert client.post("/workshops", json=bad_time).status_code == 422

    # invalid status
    bad_status = {**SAMPLE_WORKSHOP, "status": "Cancelled"}
    assert client.post("/workshops", json=bad_status).status_code == 422

    # invalid date format
    bad_date = {**SAMPLE_WORKSHOP, "workshop_date": "25-12-2026"}
    assert client.post("/workshops", json=bad_date).status_code == 422

    # non-positive capacity
    bad_cap = {**SAMPLE_WORKSHOP, "max_participants": 0}
    assert client.post("/workshops", json=bad_cap).status_code == 422
