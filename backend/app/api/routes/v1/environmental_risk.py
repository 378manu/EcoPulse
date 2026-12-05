"""API v1 environmental risk routes (Phase 5).

Mounted under ``/api/v1/environmental-risk``.
Provides air pollution risk, heat stress risk, Compound Stress Index (CSI),
and hotspot detection per H3 cell.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.schemas.ai_explanation import (
    ExplainRiskData,
    ExplainRiskRequest,
    ExplainRiskResponse,
)
from backend.app.services.ai import explain_environmental_risk
from backend.app.services.geospatial.h3_service import DEFAULT_RESOLUTION
from backend.app.services.geospatial.cell_service import build_cell_risk_data
from backend.app.services.risk.hotspot_detection import detect_hotspots

router = APIRouter(tags=["environmental-risk"])


@router.get(
    "/air-pollution",
    summary="Per-cell air pollution risk (0-100)",
)
def air_pollution_risk(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24),
    db: Session = Depends(get_db),
):
    """Return per-cell air pollution risk scores (0-100).

    Uses documented CPCB NAAQS thresholds by default.  Returns a dict
    mapping H3 cell index to air pollution risk data.
    """
    cells = build_cell_risk_data(db, resolution=resolution, hours_back=hours_back)
    result = {}
    for h3_cell, cell_data in cells.items():
        air = cell_data.get("air_pollution_risk")
        if air is not None:
            result[h3_cell] = {
                "overall_score": air.get("overall_score"),
                "highest_contributor": air.get("highest_contributor"),
                "missing_count": air.get("missing_count"),
                "methodology": air.get("methodology"),
                "per_parameter": air.get("per_parameter"),
            }
    return {"ok": True, "data": result}


@router.get(
    "/heat-stress",
    summary="Per-cell heat stress risk (0-100)",
)
def heat_stress_risk(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24),
    db: Session = Depends(get_db),
):
    """Return per-cell heat stress risk scores (0-100).

    Uses documented thresholds.  Returns a dict mapping H3 cell index
    to heat stress risk data.
    """
    cells = build_cell_risk_data(db, resolution=resolution, hours_back=hours_back)
    result = {}
    for h3_cell, cell_data in cells.items():
        heat = cell_data.get("heat_stress_risk")
        if heat is not None:
            result[h3_cell] = {
                "overall_score": heat.get("overall_score"),
                "methodology": heat.get("methodology"),
                "missing_params": heat.get("missing_params"),
                "valid_param_count": heat.get("valid_param_count"),
                "observation_count": heat.get("observation_count"),
                "per_parameter": heat.get("per_parameter"),
            }
    return {"ok": True, "data": result}


@router.get(
    "/compound-stress",
    summary="Per-cell Compound Stress Index (prototype)",
)
def compound_stress_risk(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24),
    snapshot: bool = Query(False),
    db: Session = Depends(get_db),
):
    """Return per-cell Compound Stress Index (CSI) scores.

    CSI = 0.5 × Air Pollution Risk + 0.5 × Heat Stress Risk.
    Available only when BOTH components are valid; otherwise returns None.
    """
    cells = build_cell_risk_data(
        db,
        resolution=resolution,
        hours_back=hours_back,
        snapshot_only=snapshot,
    )
    result = {}
    for h3_cell, cell_data in cells.items():
        csi = cell_data.get("compound_stress")
        if csi is not None:
            result[h3_cell] = {
                "csi": csi.get("csi"),
                "air_component": csi.get("air_component"),
                "heat_component": csi.get("heat_component"),
                "category": csi.get("category"),
                "methodology": csi.get("methodology"),
            }
    return {"ok": True, "data": result}


@router.get(
    "/hotspots",
    summary="Detect environmental hotspots across cells",
)
def hotspots(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24),
    snapshot: bool = Query(False),
    min_observations: int = Query(5, ge=1),
    max_age_hours: float = Query(48.0, ge=0.1),
    pollution_threshold: float = Query(50.0, ge=0),
    heat_threshold: float = Query(50.0, ge=0),
    csi_threshold: float = Query(50.0, ge=0),
    db: Session = Depends(get_db),
):
    """Detect cells with elevated environmental risk.

    Hotspot thresholds (0-100 scores):
    - Air Pollution Risk >= pollution_threshold
    - Heat Stress Risk >= heat_threshold
    - CSI >= csi_threshold

    Data quality gates:
    - At least min_observations observations per cell
    - Data no older than max_age_hours (freshness requirement)

    Cells with insufficient or stale data are excluded with a reason.
    Missing data is never replaced with zero.
    """
    cells = build_cell_risk_data(
        db,
        resolution=resolution,
        hours_back=hours_back,
        snapshot_only=snapshot,
    )
    hotspots_data = detect_hotspots(
        cells,
        pollution_threshold=pollution_threshold,
        heat_threshold=heat_threshold,
        csi_threshold=csi_threshold,
        min_observations=min_observations,
        max_age_hours=100000.0 if snapshot else max_age_hours,
        baseline=None,
    )
    enriched_hotspots = []
    for h in hotspots_data["hotspots"]:
        cell_info = cells.get(h["h3_cell"]) or {}
        enriched_hotspots.append(
            {
                **h,
                "centre_lat": cell_info.get("centre_lat"),
                "centre_lng": cell_info.get("centre_lng"),
            }
        )
    return {
        "ok": True,
        "data": {
            "hotspots": enriched_hotspots,
            "excluded": hotspots_data["excluded"],
            "counts": hotspots_data["counts"],
            "methodology": hotspots_data["methodology"],
        },
    }


@router.post(
    "/explain",
    response_model=ExplainRiskResponse,
    summary="Generate a validated plain-language AI explanation of structured risk data",
)
async def explain_risk(body: ExplainRiskRequest):
    """Explain backend-computed environmental values, risk scores, and CSI in
    plain language using Gemini (if configured).

    Strict data integrity: only structured backend data is sent to the LLM,
    responses containing numbers not present in the input are rejected, and if
    the LLM is unavailable the structured data is still returned with an
    explicit unavailability message.
    """
    result = await explain_environmental_risk(body.model_dump())
    return ExplainRiskResponse(ok=True, data=ExplainRiskData(**result))
