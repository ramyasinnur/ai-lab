"""
Main FastAPI Backend Entry Point.

Run from the project root directory with:
    uvicorn main:app --reload --port 8000

Swagger API documentation is available at:
    http://localhost:8000/docs
"""

from backend.app_factory import create_app

app = create_app()
