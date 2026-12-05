"""API v1 deterministic Smart Recommendation Engine routes (Feature 7)."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.schemas.monitoring import (
    RecommendationEvaluateRequest,
    RecommendationEvaluateResponse,
    RecommendationResult,
)
from backend.app.services.recommendations import evaluate_recommendations

router = APIRouter(tags=["recommendations"])


@router.post(
    "/recommendations/evaluate",
    response_model=RecommendationEvaluateResponse,
    summary="Evaluate deterministic rule-based recommendations from environmental metrics",
)
def evaluate_environmental_recommendations(body: RecommendationEvaluateRequest):
    """Run the deterministic rule engine against provided environmental metrics
    and optional backend risk/CSI scores. Returns one coordinated action list
    with rule attribution for every recommendation."""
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
