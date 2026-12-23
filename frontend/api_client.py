"""
REST API Client for Streamlit Frontend.

IMPORTANT: This frontend communicates EXCLUSIVELY with the FastAPI backend
over HTTP using the `requests` library. It NEVER connects directly to SQLite.
"""

import os
from typing import Any, Dict, List, Optional, Tuple

import requests

API_BASE_URL = os.getenv("WAR_API_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 15


class APIError(Exception):
    """Raised when a REST API call fails or returns an error HTTP status."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _extract_error(response: requests.Response) -> str:
    """Parse a user-friendly error message from FastAPI JSON responses."""
    try:
        data = response.json()
        if isinstance(data, dict) and "detail" in data:
            return str(data["detail"])
        return str(data)
    except ValueError:
        return response.text or f"HTTP {response.status_code}"


def _request(
    method: str,
    endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    json_data: Optional[Dict[str, Any]] = None,
) -> Any:
    url = f"{API_BASE_URL}{endpoint}"
    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=json_data,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.exceptions.ConnectionError as exc:
        raise APIError(
            f"Cannot connect to FastAPI backend at {API_BASE_URL}. "
            "Please start the backend server with: uvicorn main:app --reload --port 8000"
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise APIError("Backend request timed out. Please try again.") from exc

    if not response.ok:
        raise APIError(_extract_error(response), status_code=response.status_code)

    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def _download_bytes(endpoint: str, params: Optional[Dict[str, Any]] = None) -> bytes:
    url = f"{API_BASE_URL}{endpoint}"
    try:
        response = requests.get(url, params=params, timeout=30)
    except requests.exceptions.ConnectionError as exc:
        raise APIError(f"Cannot connect to FastAPI backend at {API_BASE_URL}.") from exc

    if not response.ok:
        raise APIError(_extract_error(response), status_code=response.status_code)
    return response.content


def check_backend_health() -> Tuple[bool, str]:
    """Ping FastAPI /health endpoint for sidebar status pill."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2.5)
        if response.ok:
            return True, f"API Online ({API_BASE_URL})"
        return False, f"API Error ({response.status_code})"
    except requests.RequestException:
        return False, "API Offline"


# =============================================================================
# WORKSHOP ENDPOINTS
# =============================================================================
def get_workshops(
    search: Optional[str] = None,
    department: Optional[str] = None,
    status: Optional[str] = None,
    date_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {}
    if search:
        params["search"] = search
    if department and department != "All":
        params["department"] = department
    if status and status != "All":
        params["status"] = status
    if date_filter:
        params["date"] = date_filter
    return _request("GET", "/workshops", params=params)


def get_workshop(workshop_id: int) -> Dict[str, Any]:
    return _request("GET", f"/workshops/{workshop_id}")


def create_workshop(payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("POST", "/workshops", json_data=payload)


def update_workshop(workshop_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("PUT", f"/workshops/{workshop_id}", json_data=payload)


def delete_workshop(workshop_id: int) -> Dict[str, Any]:
    return _request("DELETE", f"/workshops/{workshop_id}")


# =============================================================================
# STUDENT ENDPOINTS
# =============================================================================
def get_students(
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = None,
) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {}
    if search:
        params["search"] = search
    if department and department != "All":
        params["department"] = department
    if semester and semester > 0:
        params["semester"] = semester
    return _request("GET", "/students", params=params)


def get_student(student_id: int) -> Dict[str, Any]:
    return _request("GET", f"/students/{student_id}")


def create_student(payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("POST", "/students", json_data=payload)


def update_student(student_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("PUT", f"/students/{student_id}", json_data=payload)


def delete_student(student_id: int) -> Dict[str, Any]:
    return _request("DELETE", f"/students/{student_id}")


# =============================================================================
# ATTENDANCE ENDPOINTS
# =============================================================================
def get_attendance(
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    search: Optional[str] = None,
    status: Optional[str] = None,
    date_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {}
    if workshop_id:
        params["workshop_id"] = workshop_id
    if student_id:
        params["student_id"] = student_id
    if search:
        params["search"] = search
    if status and status != "All":
        params["status"] = status
    if date_filter:
        params["date"] = date_filter
    return _request("GET", "/attendance", params=params)


def mark_attendance(payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("POST", "/attendance", json_data=payload)


def bulk_mark_attendance(payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("POST", "/attendance/bulk", json_data=payload)


def mark_all_present(
    workshop_id: int,
    attendance_date: Optional[str] = None,
    student_ids: Optional[List[int]] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"workshop_id": workshop_id}
    if attendance_date:
        payload["attendance_date"] = attendance_date
    if student_ids:
        payload["student_ids"] = student_ids
    return _request("POST", "/attendance/mark-all-present", json_data=payload)


def update_attendance(attendance_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("PUT", f"/attendance/{attendance_id}", json_data=payload)


def delete_attendance(attendance_id: int) -> Dict[str, Any]:
    return _request("DELETE", f"/attendance/{attendance_id}")


# =============================================================================
# REPORT ENDPOINTS
# =============================================================================
def get_dashboard_stats() -> Dict[str, Any]:
    return _request("GET", "/reports/dashboard")


def get_workshop_report(workshop_id: int) -> Dict[str, Any]:
    return _request("GET", f"/reports/workshop/{workshop_id}")


def get_student_report(student_id: int) -> Dict[str, Any]:
    return _request("GET", f"/reports/student/{student_id}")


def get_date_wise_report() -> List[Dict[str, Any]]:
    return _request("GET", "/reports/date-wise")


def export_csv(
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    date_filter: Optional[str] = None,
) -> bytes:
    params: Dict[str, Any] = {}
    if workshop_id:
        params["workshop_id"] = workshop_id
    if student_id:
        params["student_id"] = student_id
    if date_filter:
        params["date"] = date_filter
    return _download_bytes("/reports/export/csv", params=params)


def export_pdf(
    workshop_id: Optional[int] = None,
    student_id: Optional[int] = None,
    date_filter: Optional[str] = None,
) -> bytes:
    params: Dict[str, Any] = {}
    if workshop_id:
        params["workshop_id"] = workshop_id
    if student_id:
        params["student_id"] = student_id
    if date_filter:
        params["date"] = date_filter
    return _download_bytes("/reports/export/pdf", params=params)
