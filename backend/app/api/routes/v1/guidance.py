"""API v1 Context-Aware Environmental Guidance routes (Feature 6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.schemas.guidance import GuidanceData, GuidanceRequest, GuidanceResponse
from backend.app.services import profile_service
from backend.app.services.guidance import generate_context_guidance

router = APIRouter(tags=["guidance"])


@router.post(
    "/guidance",
    response_model=GuidanceResponse,
    summary="Generate standard or preference-tailored non-medical environmental guidance",
)
def evaluate_context_guidance(
    body: GuidanceRequest,
    db: Session = Depends(get_db),
):
    """Return contextually tailored recommendations when ``profile_id`` is given,
    or standard Feature 7 recommendations unchanged when omitted."""
    profile = None
    if body.profile_id is not None:
        profile = profile_service.get_profile(db, body.profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found.")

    result = generate_context_guidance(
        metrics=body.metrics,
        air_risk_score=body.air_risk_score,
        heat_risk_score=body.heat_risk_score,
        csi_score=body.csi_score,
        profile=profile,
    )
    return GuidanceResponse(ok=True, data=GuidanceData(**result))


__all__ = ["router"]
