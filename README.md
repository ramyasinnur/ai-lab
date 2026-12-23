# 🎓 WORKSHOP ATTENDANCE RECORDER

A complete, full-stack **Workshop Attendance Recorder** web application built for **CSE Skill Lab – AI Assisted Software Development**.

The application follows a clean three-tier architecture where the **Streamlit frontend** communicates exclusively with the **FastAPI REST API backend**, which validates all inputs with **Pydantic** and persists data inside a relational **SQLite** database via **SQLAlchemy ORM**.

---

## ✨ Features

1. **📊 Executive Dashboard**
   - Dynamically computed KPIs: Total Workshops, Registered Students, Present/Absent Records, and Overall Attendance Percentage
   - Interactive **Plotly** charts: Workshop attendance comparison, Present vs Absent donut chart, Department-wise rate, and Workshop status overview
   - Upcoming workshops list, recent attendance activity feed, and full statistics summary table

2. **🎓 Workshop Management (Full CRUD)**
   - Create, view, edit, and delete workshops (cascades linked attendance safely)
   - Search by title/speaker/venue and filter by department, status (`Upcoming`, `Ongoing`, `Completed`), or date
   - Validates date format, time order (`end_time > start_time`), and capacity

3. **👩‍🎓 Student Management (Full CRUD)**
   - Register, view, edit, and delete student records
   - Search by name, USN, or email and filter by department & semester
   - **Duplicate USN Prevention** enforced at both the FastAPI layer (`HTTP 409 Conflict`) and SQLite `UNIQUE` constraint

4. **✅ Smart Attendance Module (Core Feature)**
   - Select workshop & date, search/filter registered students
   - One-click individual marking (**P** / **A** buttons) with instant status badges (green `PRESENT`, red `ABSENT`)
   - Multi-select checkboxes for bulk Present/Absent marking
   - One-click **Mark All Present** and **Save Unmarked as Absent**
   - Automatic duplicate attendance prevention (`UNIQUE(workshop_id, student_id)`) and automatic timestamping

5. **🗂️ Attendance Records & History**
   - View all attendance entries with search & multi-filter (workshop, date, status)
   - Flip status or delete entries inline
   - Dedicated **Student Attendance History** and **Workshop-wise View** tabs

6. **📈 Reports & Analytics + Exports**
   - Workshop-wise, Student-wise, and Date-wise reports
   - Accurate formula: `(Present Records / Total Attendance Records) × 100`
   - One-click **CSV** and styled **PDF** report downloads powered by FastAPI + ReportLab

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | Python, Streamlit, Custom CSS (Navy / White / Violet theme), Plotly, Pandas |
| **Backend** | Python, FastAPI, Uvicorn |
| **API Layer** | REST API over HTTP (`requests` library) |
| **Validation** | Pydantic v2 + `email-validator` |
| **Database** | SQLite with SQLAlchemy ORM (`PRAGMA foreign_keys=ON`) |
| **Reporting** | Python `csv` module + ReportLab (PDF) |
| **Testing** | Pytest + HTTPX (`TestClient` with isolated temp SQLite DB) |
| **Tooling** | VS Code, Python `.venv`, Git & GitHub |

---

## 📁 Project Structure

```text
workshop_attendance_recorder/
├── app.py                          # Streamlit frontend entry point
├── main.py                         # FastAPI backend entry point
├── database.py                     # Root database re-export
├── models.py                       # Root ORM models re-export
├── schemas.py                      # Root Pydantic schemas re-export
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation
├── .gitignore                      # Git ignore rules
├── assets/
│   ├── styles.css                  # Custom SaaS theme CSS
│   └── logo.svg                    # Application brand icon
├── backend/
│   ├── app_factory.py              # FastAPI app factory, CORS, error handlers
│   ├── schemas.py                  # Pydantic v2 validation schemas
│   ├── database/
│   │   ├── database.py             # SQLite engine, FK pragma, get_db()
│   │   ├── models.py               # Workshop, Student, Attendance tables
│   │   └── seed.py                 # Realistic demo data (runs once if DB empty)
│   ├── routes/
│   │   ├── workshops.py            # /workshops endpoints
│   │   ├── students.py             # /students endpoints
│   │   ├── attendance.py           # /attendance endpoints
│   │   └── reports.py              # /reports endpoints (incl. CSV/PDF)
│   └── services/
│       ├── workshop_service.py     # Workshop business logic
│       ├── student_service.py      # Student logic + unique USN checks
│       ├── attendance_service.py   # Smart attendance + bulk/upsert logic
│       └── report_service.py       # Dynamic analytics + CSV/PDF builders
├── frontend/
│   ├── api_client.py               # REST HTTP client (ZERO direct SQLite access)
│   ├── ui_components.py            # KPI cards, badges, hero header, CSS loader
│   └── pages_modules/
│       ├── dashboard.py            # Dashboard page
│       ├── workshops.py            # Workshop Management page
│       ├── students.py             # Student Management page
│       ├── smart_attendance.py     # Smart Attendance page
│       ├── attendance_records.py   # Attendance Records & History page
│       └── reports.py              # Reports & Export Center page
└── tests/
    ├── conftest.py                 # Isolated temporary SQLite fixture
    ├── test_workshops.py           # Workshop CRUD & validation tests
    ├── test_students.py            # Student CRUD & duplicate USN tests
    ├── test_attendance.py          # Marking, bulk, duplicate, edit tests
    └── test_reports.py             # Dashboard math, reports, CSV & PDF tests
```

---

## 🗄️ Database Schema (SQLite)

1. **`workshops`**: `workshop_id` (PK), `title`, `description`, `speaker`, `department`, `workshop_date`, `start_time`, `end_time`, `venue`, `max_participants`, `status`
2. **`students`**: `student_id` (PK), `name`, `usn` (`UNIQUE`), `department`, `semester`, `email`, `phone`
3. **`attendance`**: `attendance_id` (PK), `workshop_id` (FK → `workshops`), `student_id` (FK → `students`), `attendance_status` (`Present`/`Absent`), `attendance_time`, **`UNIQUE(workshop_id, student_id)`**

---

## 🌐 REST API Endpoints (Swagger at `/docs`)

| Module | Method & Endpoint | Description |
|---|---|---|
| **Workshops** | `POST /workshops` | Create workshop |
| | `GET /workshops` | List/search/filter workshops |
| | `GET /workshops/{id}` | Get single workshop |
| | `PUT /workshops/{id}` | Update workshop |
| | `DELETE /workshops/{id}` | Delete workshop |
| **Students** | `POST /students` | Register student (409 on duplicate USN) |
| | `GET /students` | List/search/filter students |
| | `GET /students/{id}` | Get single student |
| | `PUT /students/{id}` | Update student |
| | `DELETE /students/{id}` | Delete student |
| **Attendance** | `POST /attendance` | Mark attendance (409 on duplicate) |
| | `POST /attendance/bulk` | Bulk mark/update multiple students |
| | `POST /attendance/mark-all-present` | Mark all students Present |
| | `GET /attendance` | List/filter attendance records |
| | `GET /attendance/{id}` | Get single attendance entry |
| | `PUT /attendance/{id}` | Change Present/Absent status |
| | `DELETE /attendance/{id}` | Delete attendance entry |
| **Reports** | `GET /reports/dashboard` | Live dashboard KPIs & charts |
| | `GET /reports/workshop/{id}` | Workshop-wise report |
| | `GET /reports/student/{id}` | Student-wise history report |
| | `GET /reports/date-wise` | Date-wise summary |
| | `GET /reports/export/csv` | Download CSV report |
| | `GET /reports/export/pdf` | Download styled PDF report |

---

## 🚀 Installation & Running in VS Code (Windows PowerShell)

### 1. Create & Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
python -m pip install -r requirements.txt
```

### 3. Start FastAPI Backend (Terminal 1)
```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```
- Backend API: `http://127.0.0.1:8000`
- Swagger UI Docs: `http://127.0.0.1:8000/docs`

### 4. Start Streamlit Frontend (Terminal 2)
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
- Web Application: `http://localhost:8501`

### 5. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 📸 Screenshots

> _Add your screenshots here after capturing them from `http://localhost:8501` and `http://127.0.0.1:8000/docs`:_
>
> - `docs/screenshots/dashboard.png` — Executive Dashboard
> - `docs/screenshots/smart_attendance.png` — Smart Attendance Module
> - `docs/screenshots/reports.png` — Reports & Analytics
> - `docs/screenshots/swagger_docs.png` — FastAPI Swagger UI

---

## 🎓 Quick Viva Explanation

1. **Why separate Streamlit and FastAPI?**
   Decoupling frontend and backend ensures proper security, reusability, and scalability. Multiple clients (web, mobile, admin tools) can share the same REST API while keeping SQLite logic isolated in one place.
2. **How do you prevent duplicate attendance?**
   At **two layers**: first in FastAPI service logic (returns a clear `HTTP 409 Conflict` message), and second via a SQLite composite constraint `UNIQUE(workshop_id, student_id)`.
3. **Why is `PRAGMA foreign_keys=ON` important in SQLite?**
   SQLite disables foreign key enforcement by default. Enabling it on every connection guarantees referential integrity and allows `ON DELETE CASCADE` to clean up orphaned attendance rows automatically.
4. **How is attendance percentage calculated?**
   `Attendance % = (Present Records / Total Attendance Records) × 100`, dynamically computed in `backend/services/workshop_service.py` and `report_service.py`.

---

## 📄 License

Developed for academic demonstration — CSE Skill Lab (AI Assisted Software Development).
