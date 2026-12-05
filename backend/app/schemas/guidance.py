"""Pydantic schemas for Feature 6 (Context-Aware Environmental Guidance)."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GuidanceRequest(BaseModel):
    """Environmental conditions payload plus optional anonymous profile UUID."""

    metrics: Dict[str, Optional[float]] = Field(default_factory=dict)
    air_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    heat_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    csi_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    profile_id: Optional[UUID] = None


class GuidanceItem(BaseModel):
    """Single contextualized guidance item preserving its deterministic rule_id."""

    rule_id: str
    title: str
    message: str
    source: Literal["existing_rule"] = "existing_rule"
    category: str
    priority: Literal["high", "moderate", "low", "info"]
    threshold_triggered: str
    based_on: List[str] = Field(default_factory=list)


class GuidanceData(BaseModel):
    """Structured Feature 6 guidance response."""

    tailored: bool = False
    preferences_applied: List[str] = Field(default_factory=list)
    config_version: str
    guidance: List[GuidanceItem]
    rules_triggered: List[str]
    missing_parameters: List[str]
    disclaimer: str = (
        "General environmental guidance based on current environmental conditions "
        "and your optional preferences. Not medical advice."
    )


class GuidanceResponse(BaseModel):
    """API envelope for POST /api/v1/guidance."""

    ok: bool = True
    data: GuidanceData
