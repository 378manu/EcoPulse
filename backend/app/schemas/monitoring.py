"""Pydantic schemas for Location Monitoring (Feature 1) and Recommendations (Feature 7)."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


MeasurementType = Literal["MEASURED", "MODELLED", "FORECAST", "UNKNOWN"]
MetricStatus = Literal["available", "unavailable"]


def _reject_non_finite(v: float) -> float:
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError("Coordinate must be a finite number")
    return float(v)


class LocationMonitoringRequest(BaseModel):
    """Coordinates for live Open-Meteo location environmental monitoring."""

    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees [-90, 90]")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees [-180, 180]")

    @field_validator("latitude", "longitude")
    @classmethod
    def check_finite(cls, v: float) -> float:
        return _reject_non_finite(v)


class MetricObservation(BaseModel):
    """Single environmental metric with full data-integrity provenance."""

    parameter: str
    value: Optional[float] = None
    unit: str
    source: Optional[str] = None
    source_label: Optional[str] = None
    timestamp: Optional[str] = None
    measurement_type: MeasurementType = "UNKNOWN"
    status: MetricStatus = "unavailable"


class RecommendationItem(BaseModel):
    """Single rule-based coordinated recommendation."""

    rule_id: str
    rule_name: str
    category: str
    priority: Literal["high", "moderate", "low", "info"]
    title: str
    action: str
    evidence: Optional[str] = None
    threshold_triggered: str
    based_on: List[str] = Field(default_factory=list)


class RecommendationResult(BaseModel):
    """Coordinated action list produced by the deterministic rule engine."""

    config_version: str
    recommendations: List[RecommendationItem]
    rules_triggered: List[str]
    missing_parameters: List[str]
    disclaimer: str


class RecommendationEvaluateRequest(BaseModel):
    """Input metrics for evaluating deterministic recommendation rules."""

    metrics: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Canonical parameter values (pm2.5, pm10, no2, temperature, apparent_temperature, relative_humidity, uv_index, rainfall, wind_speed)",
    )
    air_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    heat_risk_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    csi_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)


class RiskSummary(BaseModel):
    """Backend-computed risk and CSI summary for the monitored location."""

    air_pollution_risk: Optional[Dict[str, Any]] = None
    heat_stress_risk: Optional[Dict[str, Any]] = None
    compound_stress: Optional[Dict[str, Any]] = None


class LocationMonitoringData(BaseModel):
    """Structured environmental monitoring payload for a coordinate."""

    latitude: float
    longitude: float
    h3_index: str
    weather: Dict[str, MetricObservation]
    air_quality: Dict[str, MetricObservation]
    risk: RiskSummary
    recommendations: RecommendationResult
    persisted_observations: int = 0
    provider_errors: Dict[str, str] = Field(default_factory=dict)
    retrieved_at: str
    disclaimer: str
    data_source_mode: Literal["live", "snapshot"] = "live"
    location_name: Optional[str] = None
    snapshot_collected_at: Optional[str] = None
    has_snapshot: Optional[bool] = None
    snapshot_message: Optional[str] = None


class DelhiSnapshotLocation(BaseModel):
    """Configured Delhi snapshot point with latest stored collection timestamp."""

    id: str
    name: str
    district: str
    latitude: float
    longitude: float
    verified: bool = True
    coordinate_status: Optional[str] = None
    has_snapshot: bool = False
    latest_collected_at: Optional[str] = None


class DelhiSnapshotLocationsResponse(BaseModel):
    """Response envelope listing configured Delhi snapshot points."""

    ok: bool = True
    data: List[DelhiSnapshotLocation]


class LocationMonitoringResponse(BaseModel):
    """API response envelope for location monitoring."""

    ok: bool = True
    data: LocationMonitoringData


class RecommendationEvaluateResponse(BaseModel):
    """API response envelope for recommendation evaluation."""

    ok: bool = True
    data: RecommendationResult
