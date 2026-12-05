"""Pydantic schemas for Personal Recommendation Engine (`POST /api/v1/recommendations/personal`).

Strict validation:
- ``extra="forbid"`` rejects unknown fields and health-related fields with 422.
- Never accepts or exposes health conditions, symptoms, medications, sensitivities, or age.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PersonalRecommendationsRequest(BaseModel):
    """Request payload for preference-adjusted recommendations."""

    model_config = ConfigDict(extra="forbid")

    metrics: Dict[str, Optional[float]] = Field(default_factory=dict)
    air_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    heat_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    csi_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    profile_id: Optional[UUID] = None


class PersonalRecommendationItem(BaseModel):
    """Single personal recommendation item traceable back to a general rule."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    source_rule_id: str
    source: Literal["general_engine"] = "general_engine"
    adjusted: bool = False
    adjustment_label: Optional[str] = None
    rule_name: str
    category: str
    priority: Literal["high", "moderate", "low", "info"]
    title: str
    action: str
    evidence: Optional[str] = None
    threshold_triggered: str
    based_on: List[str] = Field(default_factory=list)


class PersonalRecommendationsData(BaseModel):
    """Response payload for POST /api/v1/recommendations/personal."""

    model_config = ConfigDict(extra="forbid")

    personalised: bool = False
    config_version: str
    recommendations: List[PersonalRecommendationItem]
    rules_triggered: List[str]
    missing_parameters: List[str]
    disclaimer: str


class PersonalRecommendationsResponse(BaseModel):
    """API envelope for POST /api/v1/recommendations/personal."""

    model_config = ConfigDict(extra="forbid")

    ok: bool = True
    data: PersonalRecommendationsData
