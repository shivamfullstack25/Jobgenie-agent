"""Pytest configuration for backend tests."""

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine

from app.main import app


@pytest.fixture(scope="function")
def test_db():
    """Create a temporary test database for each test."""
    # Create temporary database file
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    
    # Create engine for test database
    engine = create_engine(f"sqlite:///{db_path}")
    
    # Create all tables
    SQLModel.metadata.create_all(engine)
    
    yield engine
    
    # Cleanup
    engine.dispose()
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture(scope="function")
def client(test_db):
    """Create a test client with isolated database."""
    # Override the database engine for testing
    from app.core.database import get_engine
    
    def override_get_engine():
        return test_db
    
    # Monkey patch the engine
    import app.core.database
    original_get_engine = app.core.database.get_engine
    app.core.database.get_engine = override_get_engine
    
    try:
        test_client = TestClient(app)
        yield test_client
    finally:
        # Restore original function
        app.core.database.get_engine = original_get_engine 