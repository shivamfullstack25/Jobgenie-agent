"""
Database Configuration and Connection Management
Uses environment variables for database configuration
"""

from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Database engine with environment-based configuration
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    echo=settings.log_sql_queries,  # Log SQL queries if enabled
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Database metadata
metadata = MetaData()

def get_database_session():
    """
    Get database session with proper error handling
    Used as dependency in FastAPI routes
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Aliases for backward compatibility
get_session = get_database_session
get_database = get_database_session

def init_database():
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise

def check_database_connection():
    """Check database connectivity"""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

def get_database_info():
    """Get database configuration info (for debugging)"""
    return {
        "url": settings.database_url.replace(settings.postgres_password, "***"),
        "pool_size": settings.db_pool_size,
        "max_overflow": settings.db_max_overflow,
        "pool_timeout": settings.db_pool_timeout,
        "pool_recycle": settings.db_pool_recycle,
    }

async def create_db_and_tables():
    """
    Create database tables and initial data (async version for entrypoint script)
    """
    try:
        # Call the existing init_database function
        init_database()
        logger.info("✅ Database and tables created successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to create database and tables: {e}")
        raise
