"""API v1 General and Personal Recommendation Engine routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.schemas.monitoring import (
    RecommendationEvaluateRequest,
    RecommendationEvaluateResponse,
    RecommendationResult,
)
from backend.app.schemas.personal_recommendations import (
    PersonalRecommendationsData,
    PersonalRecommendationsRequest,
    PersonalRecommendationsResponse,
)
from backend.app.services import profile_service
from backend.app.services.recommendations.personal import evaluate_personal_recommendations
from backend.app.services.recommendations.rules import evaluate_recommendations

router = APIRouter(tags=["recommendations"])


@router.post(
    "/recommendations",
    response_model=RecommendationEvaluateResponse,
    summary="Return general rule-based precautions from environmental metrics",
)
@router.post(
    "/recommendations/evaluate",
    response_model=RecommendationEvaluateResponse,
    summary="Evaluate general rule-based recommendations from environmental metrics",
)
def evaluate_environmental_recommendations(body: RecommendationEvaluateRequest):
    """Run the deterministic general rule engine against environmental metrics
    and optional backend risk/CSI scores. Never reads user profile data."""
    result = evaluate_recommendations(
        metrics=body.metrics,
        air_risk_score=body.air_risk_score,
        heat_risk_score=body.heat_risk_score,
        csi_score=body.csi_score,
    )
    return RecommendationEvaluateResponse(
        ok=True,
        data=RecommendationResult(**result),
    )


@router.post(
    "/recommendations/personal",
    response_model=PersonalRecommendationsResponse,
    summary="Return preference-adjusted guidance derived from general recommendations",
)
def evaluate_personal_environmental_recommendations(
    body: PersonalRecommendationsRequest,
    db: Session = Depends(get_db),
):
    """Apply optional outdoor/travel preferences on top of the general engine output.

    - Missing ``profile_id``: returns general list unchanged with ``personalised: false``.
    - Unknown ``profile_id``: returns 404.
    - Never reads or uses health conditions, symptoms, medications, sensitivities, or age.
    """
    profile_prefs = None
    if body.profile_id is not None:
        profile = profile_service.get_profile(db, body.profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found.")
        profile_prefs = {
            "outdoor_activity_level": profile.outdoor_activity_level,
            "outdoor_time_band": profile.outdoor_time_band,
            "travel_mode": profile.travel_mode,
        }

    result = evaluate_personal_recommendations(
        metrics=body.metrics,
        air_risk_score=body.air_risk_score,
        heat_risk_score=body.heat_risk_score,
        csi_score=body.csi_score,
        profile=profile_prefs,
    )
    return PersonalRecommendationsResponse(
        ok=True,
        data=PersonalRecommendationsData(**result),
    )


__all__ = ["router"]
