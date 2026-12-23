"""
FastAPI Application Factory.

Configures lifespan database initialization, CORS middleware,
consistent JSON error handling, health check endpoint, and all routers.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from backend.database.database import SessionLocal, init_db
from backend.database.seed import seed_database
from backend.routes import attendance, reports, students, workshops


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables and seed demo data on startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="Workshop Attendance Recorder API",
        description=(
            "Full-stack REST API powering the Workshop Attendance Recorder system. "
            "Manages workshops, students, smart attendance recording, duplicate prevention, "
            "dynamic dashboard analytics, and CSV/PDF reporting."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        errors = []
        for err in exc.errors():
            field = " -> ".join(str(loc) for loc in err["loc"] if loc != "body")
            errors.append(f"{field}: {err['msg']}" if field else err["msg"])
        return JSONResponse(
            status_code=422,
            content={"detail": " | ".join(errors), "errors": errors},
        )

    @app.exception_handler(IntegrityError)
    async def integrity_exception_handler(_request: Request, _exc: IntegrityError):
        return JSONResponse(
            status_code=409,
            content={"detail": "Database constraint violation (duplicate or invalid reference)."},
        )

    @app.get("/", tags=["Health"])
    def root():
        return {
            "application": "Workshop Attendance Recorder API",
            "status": "online",
            "docs_url": "/docs",
            "version": "1.0.0",
        }

    @app.get("/health", tags=["Health"])
    def health_check():
        return {"status": "healthy"}

    # Register REST API routers
    app.include_router(workshops.router)
    app.include_router(students.router)
    app.include_router(attendance.router)
    app.include_router(reports.router)

    return app
