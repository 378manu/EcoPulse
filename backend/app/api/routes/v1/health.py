"""API v1 health routes.

Mounted under ``/api/v1``.  The database endpoint reports connectivity
accurately: when PostgreSQL cannot be reached it returns HTTP 503 instead
of fabricating a successful result.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.database import get_db
from ....schemas.responses import APIResponse, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=APIResponse[HealthResponse])
def api_health():
    return APIResponse(ok=True, data=HealthResponse(status="healthy"))


@router.get("/health/database", response_model=APIResponse[HealthResponse])
def api_health_database(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503, detail="Database connection unavailable"
        ) from exc
    return APIResponse(
        ok=True, data=HealthResponse(status="healthy", database="connected")
    )
