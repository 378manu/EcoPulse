"""Database health service.

Kept free of FastAPI specifics so it can be reused by routes, CLI tooling,
or background jobs without importing the web layer.
"""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.database import engine


def check_database() -> tuple[bool, str]:
    """Return ``(ok, database_status)`` without raising.

    PostgreSQL may be unreachable in development; callers must treat a
    ``False`` result as "unavailable" rather than failing the request.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError:
        return False, "disconnected"
