"""Tests for Student CRUD, duplicate USN prevention, search/filter, and validation."""


SAMPLE_STUDENT = {
    "name": "Aarav Sharma",
    "usn": "1rv23cs001",  # lowercase intentionally to verify normalization
    "department": "CSE",
    "semester": 5,
    "email": "aarav.sharma@college.edu",
    "phone": "9876543210",
}


def test_student_crud_and_usn_normalization(client):
    res = client.post("/students", json=SAMPLE_STUDENT)
    assert res.status_code == 201
    st = res.json()
    sid = st["student_id"]
    assert st["usn"] == "1RV23CS001"

    # Read
    assert client.get(f"/students/{sid}").status_code == 200

    # Update
    upd = client.put(f"/students/{sid}", json={"semester": 6, "name": "Aarav S."})
    assert upd.status_code == 200
    assert upd.json()["semester"] == 6
    assert upd.json()["name"] == "Aarav S."

    # Delete
    assert client.delete(f"/students/{sid}").status_code == 200
    assert client.get(f"/students/{sid}").status_code == 404


def test_duplicate_usn_prevented(client):
    assert client.post("/students", json=SAMPLE_STUDENT).status_code == 201

    dup = client.post("/students", json={**SAMPLE_STUDENT, "name": "Another Student"})
    assert dup.status_code == 409
    assert "already registered" in dup.json()["detail"].lower()

    # Also block updating a second student to an existing USN
    second = client.post(
        "/students",
        json={
            **SAMPLE_STUDENT,
            "name": "Diya Patel",
            "usn": "1RV23CS002",
            "email": "diya@college.edu",
        },
    ).json()
    upd_dup = client.put(f"/students/{second['student_id']}", json={"usn": "1RV23CS001"})
    assert upd_dup.status_code == 409


def test_student_search_and_filter(client):
    client.post("/students", json=SAMPLE_STUDENT)
    client.post(
        "/students",
        json={
            "name": "Meghana Iyer",
            "usn": "1RV23EC008",
            "department": "ECE",
            "semester": 7,
            "email": "meghana@college.edu",
            "phone": "9740998877",
        },
    )

    assert len(client.get("/students", params={"search": "Aarav"}).json()) == 1
    assert len(client.get("/students", params={"search": "1RV23EC"}).json()) == 1
    assert len(client.get("/students", params={"department": "ECE"}).json()) == 1
    assert len(client.get("/students", params={"semester": 7}).json()) == 1


def test_student_invalid_inputs(client):
    # invalid email
    assert client.post("/students", json={**SAMPLE_STUDENT, "email": "not-an-email"}).status_code == 422
    # invalid semester
    assert client.post("/students", json={**SAMPLE_STUDENT, "semester": 10}).status_code == 422
    # short phone
    assert client.post("/students", json={**SAMPLE_STUDENT, "phone": "123"}).status_code == 422
    # bad USN characters
    assert client.post("/students", json={**SAMPLE_STUDENT, "usn": "1RV-@#"}).status_code == 422
