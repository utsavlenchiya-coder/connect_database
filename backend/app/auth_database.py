"""
Dedicated authentication database configuration.

This module keeps user-auth data isolated from the main application database.
By default it targets the local QueryVerse PostgreSQL instance requested by the
product requirements.
"""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.logger import get_logger
from app.core.settings import settings

logger = get_logger(__name__)

auth_engine = create_engine(
    settings.AUTH_DATABASE_URL,
    pool_pre_ping=True,
    future=True,
)

AuthSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=auth_engine,
)

AuthBase = declarative_base()


def get_auth_db() -> Generator[Session, None, None]:
    db = AuthSessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_auth_db() -> None:
    logger.info("Initializing authentication database tables...")
    AuthBase.metadata.create_all(bind=auth_engine)
    logger.info("Authentication database ready")
