"""API v1 General Recommendation Engine routes (Feature 7)."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.schemas.monitoring import (
    RecommendationEvaluateRequest,
    RecommendationEvaluateResponse,
    RecommendationResult,
)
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


__all__ = ["router"]
