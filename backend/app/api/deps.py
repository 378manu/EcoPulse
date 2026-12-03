"""Database session dependency (re-exported from backend.database)."""

from backend.database import get_db  # noqa: F401

__all__ = ["get_db"]
