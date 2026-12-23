"""Root database module re-exporting the backend SQLite setup."""

from backend.database.database import (
    Base,
    DATABASE_URL,
    DB_PATH,
    SessionLocal,
    engine,
    get_db,
    init_db,
)

__all__ = [
    "Base",
    "DATABASE_URL",
    "DB_PATH",
    "SessionLocal",
    "engine",
    "get_db",
    "init_db",
]
