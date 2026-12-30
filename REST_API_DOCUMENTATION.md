# Workshop Attendance Recorder — REST API Documentation

**API Version:** `1.0.0`  
**Framework:** FastAPI + Pydantic v2 + SQLAlchemy ORM (SQLite)  
**Base URL (Local):** `http://127.0.0.1:8000`  
**Interactive Swagger UI:** `http://127.0.0.1:8000/docs`  
**ReDoc Documentation:** `http://127.0.0.1:8000/redoc`  
**OpenAPI JSON Schema:** `http://127.0.0.1:8000/openapi.json`

---

## General Conventions

- **Content Type:** All JSON endpoints accept and return `application/json`. Export endpoints return `text/csv; charset=utf-8` or `application/pdf`.
- **Authentication:** None (academic demo API).
- **CORS:** Enabled for all origins (`*`), methods, and headers.
- **Database Integrity:** SQLite runs with `PRAGMA foreign_keys=ON`. Deleting a workshop or student cascades and removes their linked attendance records.

### Standard Error Responses

| Status Code | Meaning | Example Response |
|---|---|---|
| `404 Not Found` | Requested workshop, student, or attendance record does not exist | `{"detail": "Workshop with ID 99 not found."}` |
| `409 Conflict` | Duplicate USN, duplicate `(workshop_id, student_id)` attendance, or DB constraint error | `{"detail": "A student with USN '1RV23CS001' is already registered."}` |
| `422 Unprocessable Entity` | Request body or query parameter validation failure | `{"detail": "end_time: end_time must be after start_time.", "errors": ["end_time: end_time must be after start_time."]}` |

---

## Endpoint Summary

| Group | Method | Endpoint | Description | Success Code |
|---|---|---|---|---|
| **Health** | `GET` | `/` | API metadata and status | `200` |
| **Health** | `GET` | `/health` | Health check | `200` |
| **Workshops** | `POST` | `/workshops` | Create a new workshop | `201` |
| **Workshops** | `GET` | `/workshops` | List/search/filter workshops | `200` |
| **Workshops** | `GET` | `/workshops/{workshop_id}` | Get workshop by ID | `200` |
| **Workshops** | `PUT` | `/workshops/{workshop_id}` | Update workshop details | `200` |
| **Workshops** | `DELETE` | `/workshops/{workshop_id}` | Delete workshop and linked attendance | `200` |
| **Students** | `POST` | `/students` | Register a new student (unique USN) | `201` |
| **Students** | `GET` | `/students` | List/search/filter students | `200` |
| **Students** | `GET` | `/students/{student_id}` | Get student by ID | `200` |
| **Students** | `PUT` | `/students/{student_id}` | Update student details | `200` |
| **Students** | `DELETE` | `/students/{student_id}` | Delete student and linked attendance | `200` |
| **Attendance** | `POST` | `/attendance` | Mark single student attendance | `201` |
| **Attendance** | `POST` | `/attendance/bulk` | Bulk mark/update multiple students | `200` |
| **Attendance** | `POST` | `/attendance/mark-all-present` | Mark all (or subset) Present | `200` |
| **Attendance** | `GET` | `/attendance` | List/filter attendance records | `200` |
| **Attendance** | `GET` | `/attendance/{attendance_id}` | Get attendance record by ID | `200` |
| **Attendance** | `PUT` | `/attendance/{attendance_id}` | Update attendance status | `200` |
| **Attendance** | `DELETE` | `/attendance/{attendance_id}` | Delete attendance record | `200` |
| **Reports** | `GET` | `/reports/dashboard` | Live dashboard KPIs and chart data | `200` |
| **Reports** | `GET` | `/reports/workshop/{workshop_id}` | Detailed workshop report | `200` |
| **Reports** | `GET` | `/reports/student/{student_id}` | Student attendance history | `200` |
| **Reports** | `GET` | `/reports/date-wise` | Date-wise attendance summary | `200` |
| **Reports** | `GET` | `/reports/export/csv` | Download attendance report (CSV) | `200` |
| **Reports** | `GET` | `/reports/export/pdf` | Download attendance report (PDF) | `200` |

---

## 1. Health Endpoints

### `GET /`
Returns API metadata and online status.

**Response (`200 OK`):**
```json
{
  "application": "Workshop Attendance Recorder API",
  "status": "online",
  "docs_url": "/docs",
  "version": "1.0.0"
}
```

### `GET /health`
Simple liveness check used by the Streamlit frontend status badge.

**Response (`200 OK`):**
```json
{
  "status": "healthy"
}
```

---

## 2. Workshops (`/workshops`)

### Validation Rules
- `title`: required on create, string, 3–200 chars (trimmed, non-blank)
- `description`: optional string, max 1500 chars (defaults to `""`)
- `speaker`: required on create, string, 2–150 chars
- `department`: required on create, string, 2–100 chars
- `workshop_date`: required on create, valid calendar date in `YYYY-MM-DD`
- `start_time`, `end_time`: required on create, 24-hour `HH:MM`; `end_time` must be after `start_time`
- `venue`: required on create, string, 2–150 chars
- `max_participants`: required on create, integer `1`–`2000`
- `status`: `"Upcoming"` | `"Ongoing"` | `"Completed"` (defaults to `"Upcoming"`)

### `POST /workshops`
Creates a new workshop.

**Request Body:**
```json
{
  "title": "Introduction to FastAPI",
  "description": "Hands-on REST API workshop",
  "speaker": "Dr. Ananya Rao",
  "department": "CSE",
  "workshop_date": "2026-12-30",
  "start_time": "10:00",
  "end_time": "12:00",
  "venue": "Auditorium A",
  "max_participants": 120,
  "status": "Upcoming"
}
```

**Response (`201 Created`):**
```json
{
  "title": "Introduction to FastAPI",
  "description": "Hands-on REST API workshop",
  "speaker": "Dr. Ananya Rao",
  "department": "CSE",
  "workshop_date": "2026-12-30",
  "start_time": "10:00",
  "end_time": "12:00",
  "venue": "Auditorium A",
  "max_participants": 120,
  "status": "Upcoming",
  "workshop_id": 1,
  "total_marked": 0,
  "present_count": 0,
  "absent_count": 0,
  "attendance_percentage": 0.0
}
```

### `GET /workshops`
Lists workshops ordered by `workshop_date` descending, then `workshop_id` descending.

**Query Parameters (all optional):**
- `search`: case-insensitive match on `title`, `speaker`, `venue`, or `description`
- `department`: exact match (value `"All"` disables filter)
- `status`: `"Upcoming"` | `"Ongoing"` | `"Completed"` (value `"All"` disables filter)
- `date`: exact match on `workshop_date` (`YYYY-MM-DD`)

**Response (`200 OK`):** Array of `WorkshopResponse` objects.

### `GET /workshops/{workshop_id}`
Fetches a single workshop enriched with live attendance stats. Returns `404` if not found.

### `PUT /workshops/{workshop_id}`
Updates one or more workshop fields (partial update supported). Checks that the resulting `end_time > start_time`, returning `422` otherwise.

**Request Body (example):**
```json
{
  "status": "Ongoing",
  "venue": "Seminar Hall 2"
}
```

**Response (`200 OK`):** Updated `WorkshopResponse`.

### `DELETE /workshops/{workshop_id}`
Deletes a workshop and cascade-deletes all its attendance records.

**Response (`200 OK`):**
```json
{
  "message": "Workshop 'Introduction to FastAPI' (ID 1) deleted successfully."
}
```

---

## 3. Students (`/students`)

### Validation Rules
- `name`: required on create, string, 2–150 chars
- `usn`: required on create, normalized to uppercase with spaces removed; must match `^[A-Z0-9]{4,20}$`; **unique** across all students (`409` on duplicate)
- `department`: required on create, string, 2–100 chars
- `semester`: required on create, integer `1`–`8`
- `email`: required on create, valid email address (`EmailStr`)
- `phone`: required on create, 7–15 digits (optional `+`, `-`, spaces)

### `POST /students`
Registers a new student. Returns `409 Conflict` if the USN already exists.

**Request Body:**
```json
{
  "name": "Priya Nair",
  "usn": "1RV23CS001",
  "department": "CSE",
  "semester": 5,
  "email": "priya.nair@example.edu",
  "phone": "+91 9876543210"
}
```

**Response (`201 Created`):**
```json
{
  "name": "Priya Nair",
  "usn": "1RV23CS001",
  "department": "CSE",
  "semester": 5,
  "email": "priya.nair@example.edu",
  "phone": "+91 9876543210",
  "student_id": 1
}
```

### `GET /students`
Lists students ordered by `usn` ascending.

**Query Parameters (all optional):**
- `search`: case-insensitive match on `name`, `usn`, or `email`
- `department`: exact match (value `"All"` disables filter)
- `semester`: integer `1`–`8`

**Response (`200 OK`):** Array of `StudentResponse` objects.

### `GET /students/{student_id}`
Fetches a single student by ID. Returns `404` if not found.

### `PUT /students/{student_id}`
Updates one or more student fields. Returns `409` if updating `usn` to one belonging to another student.

**Request Body (example):**
```json
{
  "semester": 6,
  "phone": "+91 9123456780"
}
```

**Response (`200 OK`):** Updated `StudentResponse`.

### `DELETE /students/{student_id}`
Deletes a student and cascade-deletes their attendance history.

**Response (`200 OK`):**
```json
{
  "message": "Student 'Priya Nair' (1RV23CS001) deleted successfully."
}
```

---

## 4. Attendance (`/attendance`)

### Rules
- `attendance_status`: `"Present"` | `"Absent"`
- `attendance_date` (optional): `YYYY-MM-DD`; combined with current server time (`HH:MM:SS`) to form `attendance_time` (`YYYY-MM-DD HH:MM:SS`). Defaults to today's date.
- Duplicate prevention: composite `UNIQUE(workshop_id, student_id)` enforced at both the service layer and SQLite schema.

### `POST /attendance`
Marks attendance for a single student in a workshop. Returns `404` if workshop/student is missing, or `409 Conflict` if already recorded (use `PUT /attendance/{attendance_id}` to change status).

**Request Body:**
```json
{
  "workshop_id": 1,
  "student_id": 1,
  "attendance_status": "Present",
  "attendance_date": "2026-12-30"
}
```

**Response (`201 Created`):**
```json
{
  "attendance_id": 1,
  "workshop_id": 1,
  "student_id": 1,
  "attendance_status": "Present",
  "attendance_time": "2026-12-30 10:15:42",
  "student_name": "Priya Nair",
  "usn": "1RV23CS001",
  "department": "CSE",
  "semester": 5,
  "workshop_title": "Introduction to FastAPI",
  "workshop_date": "2026-12-30"
}
```

### `POST /attendance/bulk`
Atomically creates or updates attendance for multiple students in one request. Returns `404` if the workshop or any `student_id` is not found.

**Request Body:**
```json
{
  "workshop_id": 1,
  "attendance_date": "2026-12-30",
  "update_existing": true,
  "records": [
    { "student_id": 1, "attendance_status": "Present" },
    { "student_id": 2, "attendance_status": "Absent" }
  ]
}
```

**Response (`200 OK`):**
```json
{
  "workshop_id": 1,
  "created_count": 1,
  "updated_count": 0,
  "skipped_count": 1,
  "total_processed": 2,
  "message": "Saved attendance: 1 new, 0 updated, 1 unchanged/skipped."
}
```

### `POST /attendance/mark-all-present`
Marks all registered students (or the optional `student_ids` subset) as `"Present"` for a workshop.

**Request Body:**
```json
{
  "workshop_id": 1,
  "attendance_date": "2026-12-30",
  "student_ids": null
}
```

**Response (`200 OK`):** `BulkAttendanceSummary` object (same format as `/attendance/bulk`).

### `GET /attendance`
Lists attendance records joined with student and workshop metadata, ordered by `attendance_time` descending.

**Query Parameters (all optional):**
- `workshop_id`: integer `>= 1`
- `student_id`: integer `>= 1`
- `search`: case-insensitive match on student `name`, `usn`, or workshop `title`
- `status`: `"Present"` | `"Absent"` (value `"All"` disables filter)
- `date`: matches `attendance_time` date prefix or `workshop_date` (`YYYY-MM-DD`)

**Response (`200 OK`):** Array of `AttendanceResponse` objects.

### `GET /attendance/{attendance_id}`
Fetches a single attendance record by ID. Returns `404` if not found.

### `PUT /attendance/{attendance_id}`
Updates an existing record's status and refreshes its timestamp.

**Request Body:**
```json
{
  "attendance_status": "Absent",
  "attendance_date": "2026-12-30"
}
```

**Response (`200 OK`):** Updated `AttendanceResponse`.

### `DELETE /attendance/{attendance_id}`
Deletes an attendance entry.

**Response (`200 OK`):**
```json
{
  "message": "Attendance record ID 1 deleted successfully."
}
```

---

## 5. Reports & Analytics (`/reports`)

**Attendance Percentage Formula:**  
`Attendance % = round((present_count / total_records) * 100, 2)` (returns `0.0` when `total_records == 0`).

### `GET /reports/dashboard`
Returns live KPIs, upcoming workshops, recent activity feed, per-workshop stats, department distribution, and status distribution.

**Response (`200 OK` — `DashboardStats`):**
```json
{
  "total_workshops": 4,
  "upcoming_workshops_count": 1,
  "ongoing_workshops_count": 1,
  "completed_workshops_count": 2,
  "total_students": 12,
  "total_attendance_records": 30,
  "total_present": 24,
  "total_absent": 6,
  "overall_attendance_percentage": 80.0,
  "upcoming_workshops": [],
  "recent_activities": [],
  "workshop_statistics": [],
  "department_distribution": [],
  "status_distribution": []
}
```

### `GET /reports/workshop/{workshop_id}`
Returns detailed statistics and attendance records for one workshop (`WorkshopReport`). Returns `404` if not found.

**Response Fields:** `workshop`, `total_registered_students`, `total_records`, `present_count`, `absent_count`, `unmarked_count`, `attendance_percentage`, `records`.

### `GET /reports/student/{student_id}`
Returns attendance history and totals for one student (`StudentReport`). Returns `404` if not found.

**Response Fields:** `student`, `total_records`, `present_count`, `absent_count`, `attendance_percentage`, `records`.

### `GET /reports/date-wise`
Returns an array of date-wise summary objects (`DateWiseReportItem`):

```json
[
  {
    "attendance_date": "2026-12-30",
    "total_records": 10,
    "present_count": 8,
    "absent_count": 2,
    "attendance_percentage": 80.0,
    "workshops_count": 1
  }
]
```

### `GET /reports/export/csv`
Downloads attendance records as a CSV file (`Content-Disposition: attachment`).

**Query Parameters (all optional):**
- `workshop_id`: integer `>= 1` (filename: `workshop_{id}_attendance.csv`)
- `student_id`: integer `>= 1` (filename: `student_{id}_attendance.csv`)
- `date`: `YYYY-MM-DD` (default filename: `workshop_attendance_report.csv`)

### `GET /reports/export/pdf`
Downloads attendance records as a styled ReportLab PDF file (`Content-Disposition: attachment`).

**Query Parameters (all optional):**
- `workshop_id`: integer `>= 1` (filename: `workshop_{id}_attendance.pdf`)
- `student_id`: integer `>= 1` (filename: `student_{id}_attendance.pdf`)
- `date`: `YYYY-MM-DD` (default filename: `workshop_attendance_report.pdf`)

---

## Quick `curl` Examples

```bash
# Health check
curl http://127.0.0.1:8000/health

# List workshops filtered by status
curl "http://127.0.0.1:8000/workshops?status=Upcoming"

# Create a student
curl -X POST http://127.0.0.1:8000/students \
  -H "Content-Type: application/json" \
  -d '{"name":"Priya Nair","usn":"1RV23CS001","department":"CSE","semester":5,"email":"priya@example.edu","phone":"9876543210"}'

# Mark attendance
curl -X POST http://127.0.0.1:8000/attendance \
  -H "Content-Type: application/json" \
  -d '{"workshop_id":1,"student_id":1,"attendance_status":"Present"}'

# Export PDF report
curl -o attendance_report.pdf "http://127.0.0.1:8000/reports/export/pdf?workshop_id=1"
```
