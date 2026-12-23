"""
Pytest fixtures providing an isolated SQLite database per test session.

Uses FastAPI's dependency override so tests NEVER modify the live demo DB.
"""

from pathlib import Path
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app_factory import create_app  # noqa: E402
from backend.database.database import Base, get_db  # noqa: E402
from backend.database import models  # noqa: E402, F401


@pytest.fixture()
def client():
    """Create a fresh FastAPI TestClient wired to a temporary SQLite database."""
    tmp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_path = Path(tmp_file.name)
    tmp_file.close()

    test_engine = create_engine(
        f"sqlite:///{tmp_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def _set_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Do not run lifespan seed against the production DB
    app.router.lifespan_context = _noop_lifespan

    with TestClient(app) as test_client:
        yield test_client

    test_engine.dispose()
    try:
        if tmp_path.exists():
            tmp_path.unlink()
    except OSError:
        pass


from contextlib import asynccontextmanager  # noqa: E402


@asynccontextmanager
async def _noop_lifespan(_app):
    yield
