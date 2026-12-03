import logging

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.config import settings
from backend.database import engine
from backend.app.main import create_app
from backend.app.utils.exceptions import http_exception_handler, unhandled_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException


app = create_app()

logger = logging.getLogger(__name__)


@app.get("/")
def home():
    return {
        "message": "Welcome to EcoPulse API",
        "status": "Running",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/health/database")
def database_health_check():
    ok, database_status = _check_database()
    if not ok:
        logger.error("Database health check failed: database=%s", database_status)
        raise HTTPException(
            status_code=503, detail="Database connection unavailable"
        ) from None
    return {"status": "healthy", "database": database_status}


def _check_database() -> tuple[bool, str]:
    """Probe the database without blocking application startup.

    ``create_engine`` connects lazily, so importing this module never
    requires PostgreSQL.  The connection is only attempted here.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError:
        return False, "disconnected"
