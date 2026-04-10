"""
Database Configuration

This module provides SQLAlchemy database configuration and session management
for the application. It creates the database engine, session factory, and
base class for all SQLAlchemy models.

Usage:
    from app.database import get_db, Base
    
    # Use in FastAPI dependencies
    db: Session = Depends(get_db)
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import logging

from app.core.settings import settings
from app.core.constants import (
    WARNING_DROPPING_ALL_TABLES,
    WARNING_ALL_TABLES_DROPPED,
)

logger = logging.getLogger(__name__)

# Create SQLAlchemy engine with connection pooling
# Only apply pool settings for non-SQLite databases (SQLite doesn't support pooling)
if "sqlite" in settings.DATABASE_URL:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=settings.DEBUG,  # Log SQL queries in debug mode
        pool_pre_ping=True,  # Verify connections before using them
    )
else:
    # Use connection pooling for PostgreSQL, MySQL, etc.
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,  # Log SQL queries in debug mode
        pool_pre_ping=True,  # Verify connections before using them
        pool_size=settings.DB_POOL_SIZE,  # Number of connections to maintain
        max_overflow=settings.DB_MAX_OVERFLOW,  # Maximum overflow connections
        pool_timeout=settings.DB_POOL_TIMEOUT,  # Seconds to wait for connection
        pool_recycle=settings.DB_POOL_RECYCLE,  # Recycle connections after this many seconds
        pool_reset_on_return='rollback',  # Clean state for reused connections
    )
    logger.info(
        f"Database connection pool configured: "
        f"pool_size={settings.DB_POOL_SIZE}, "
        f"max_overflow={settings.DB_MAX_OVERFLOW}, "
        f"pool_timeout={settings.DB_POOL_TIMEOUT}s, "
        f"pool_recycle={settings.DB_POOL_RECYCLE}s"
    )

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency function that yields a database session.
    
    This function is used as a FastAPI dependency to provide a database
    session to route handlers. It ensures the session is properly closed
    after the request is complete, even if an exception occurs.
    
    Yields:
        Session: SQLAlchemy database session that can be used for database
            operations. The session is automatically closed when the generator
            exits.
    
    Returns:
        Generator[Session, None, None]: Generator that yields database sessions
    
    Example:
        >>> @router.get("/users")
        ... def get_users(db: Session = Depends(get_db)):
        ...     users = db.query(User).all()
        ...     return users
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize the database by creating all tables.
    
    This function creates all tables defined by SQLAlchemy models
    that inherit from Base. It should be called once during application
    startup, typically in the application initialization code.
    
    Note:
        In production, use Alembic migrations instead of this function
        for better version control and migration management.
    
    Returns:
        None: Creates tables in the database and logs the result.
    """
    logger.info("Initializing database...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully")


def drop_db() -> None:
    """Drop all database tables.
    
    WARNING: This will delete all data! Only use for testing or development.
    This function should never be called in production environments.
    
    Returns:
        None: Drops all tables from the database and logs the operation.
    """
    logger.warning(WARNING_DROPPING_ALL_TABLES)
    Base.metadata.drop_all(bind=engine)
    logger.warning(WARNING_ALL_TABLES_DROPPED)

