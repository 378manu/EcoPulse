"""Pydantic schemas for Geospatial H3 Risk Map endpoints (Feature 3)."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


ReadinessStatus = Literal["sufficient", "partial", "insufficient_data"]


class CellSourceInfo(BaseModel):
    """Data source and measurement type attribution for an H3 cell."""

    source_id: str
    provider: str
    measurement_type: str


class CellDataQuality(BaseModel):
    """Observation coverage summary for an H3 cell."""

    total_observations: int = 0
    parameters: List[str] = Field(default_factory=list)
    has_data: bool = False


class CellRiskItem(BaseModel):
    """Full H3 cell risk payload."""

    h3_index: str
    resolution: int
    centre_lat: float
    centre_lng: float
    polygon: Dict[str, Any]
    parameters: Dict[str, Any] = Field(default_factory=dict)
    air_pollution_risk: Optional[Dict[str, Any]] = None
    heat_stress_risk: Optional[Dict[str, Any]] = None
    compound_stress: Optional[Dict[str, Any]] = None
    readiness_status: ReadinessStatus = "insufficient_data"
    sources: List[CellSourceInfo] = Field(default_factory=list)
    missing_reasons: List[str] = Field(default_factory=list)
    newest_ts: Optional[str] = None
    data_quality: CellDataQuality


class CellListPayload(BaseModel):
    """Paginated list of H3 cells."""

    cells: List[CellRiskItem]
    total: int
    limit: int
    offset: int
    resolution: int


class CellListResponse(BaseModel):
    """API envelope for listing H3 cells."""

    ok: bool = True
    data: CellListPayload


class CellDetailResponse(BaseModel):
    """API envelope for single H3 cell detail."""

    ok: bool = True
    data: CellRiskItem


class GeoJSONFeature(BaseModel):
    """GeoJSON Polygon Feature for one H3 cell."""

    type: Literal["Feature"] = "Feature"
    geometry: Dict[str, Any]
    properties: Dict[str, Any]


class GeoJSONFeatureCollection(BaseModel):
    """Standard GeoJSON FeatureCollection of H3 cells."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: List[GeoJSONFeature]
    metadata: Dict[str, Any] = Field(default_factory=dict)
