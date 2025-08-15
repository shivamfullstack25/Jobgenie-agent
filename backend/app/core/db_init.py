"""Database initialization utilities."""

from sqlmodel import SQLModel

from app.core.database import get_engine


def init_db() -> None:
    """Initialize database tables.
    
    Note: This is for local development only.
    Use Alembic migrations for production.
    """
    engine = get_engine()
    SQLModel.metadata.create_all(engine) 