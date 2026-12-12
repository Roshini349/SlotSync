
import sys
from pathlib import Path

# Add the project root (E:\SlotSync) to Python's import path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app import main


@pytest.fixture
def test_engine():

    # Create a temporary SQLite database in memory.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Create all SlotSync tables in the temporary database.
    Base.metadata.create_all(bind=engine)

    yield engine

    # Remove the temporary tables after testing.
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    db = TestingSessionLocal()

    yield db

    db.close()


@pytest.fixture
def client(test_engine, db_session, monkeypatch):

    # Redirect the application to the temporary test database.
    monkeypatch.setattr(main, "engine", test_engine)

    # Prevent application startup from seeding real database data.
    monkeypatch.setattr(main, "seed_data", lambda: None)

    # Override the normal database dependency.
    def override_get_db():
        yield db_session

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as test_client:
        yield test_client

    # Clear dependency overrides after testing.
    main.app.dependency_overrides.clear()
