"""Test configuration: an isolated in-memory SQLite database, seeded fresh for each test."""

import os

# Must be set before any app module is imported so Settings/engine pick them up.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ENVIRONMENT"] = "test"
os.environ["SEED_ON_STARTUP"] = "true"
os.environ["GEMINI_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_database():
    Base.metadata.drop_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:  # runs the lifespan → creates tables + seeds
        yield c


@pytest.fixture
def db():
    from app.database.init_db import init_db
    init_db(seed=True)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
