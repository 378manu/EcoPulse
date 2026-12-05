"""Pydantic schemas for AI Environmental Risk Analysis explanation layer (Feature 5)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ExplainRiskRequest(BaseModel):
    """Structured environmental risk payload passed to the AI explanation service.

    Only these backend-supplied values are sent to the LLM; the LLM never
    invents, calculates, or modifies any numbers.
    """

    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    h3_index: Optional[str] = None
    weather: Dict[str, Any] = Field(default_factory=dict)
    air_quality: Dict[str, Any] = Field(default_factory=dict)
    aqi: Optional[float] = None
    air_pollution_risk: Optional[Dict[str, Any]] = None
    heat_stress_risk: Optional[Dict[str, Any]] = None
    compound_stress: Optional[Dict[str, Any]] = None
    recommendations: Optional[List[Dict[str, Any]]] = None
    data_status: str = Field(
        default="available",
        description="Overall data status (e.g. available, partial, insufficient_data)",
    )
    sources: List[str] = Field(default_factory=list)
    timestamp: Optional[str] = None


class ExplanationBullet(BaseModel):
    """Single evidence-backed statement or recommendation."""

    statement: str
    evidence: str
    formatted: str


class ExplainRiskData(BaseModel):
    """Result returned by the AI explanation endpoint (always includes structured data)."""

    ai_available: bool
    explanation: Optional[str] = None
    environmental_summary: List[ExplanationBullet] = Field(default_factory=list)
    recommendations: List[ExplanationBullet] = Field(default_factory=list)
    message: str
    error_category: Optional[str] = None
    validation_passed: bool = False
    rejected_reason: Optional[str] = None
    model: Optional[str] = None
    structured_data: Dict[str, Any]
    disclaimer: str = "This explanation is generated from EcoPulse data. It is not medical advice."


class ExplainRiskResponse(BaseModel):
    """API response envelope for AI risk explanation."""

    ok: bool = True
    data: ExplainRiskData
