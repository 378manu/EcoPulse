"""API v1 geospatial routes (Phase 5).

Mounted under ``/api/v1/geospatial``.
Provides H3 hexagonal cell polygons with environmental risk data:
- GET /geospatial/cells — list cells with risk data (paginated)
- GET /geospatial/cells/{h3_index} — single cell detail
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.services.geospatial.h3_service import (
    DEFAULT_RESOLUTION,
    cell_to_geojson,
    validate_cell,
)
from backend.app.services.geospatial.cell_service import build_cell_risk_data

router = APIRouter(tags=["geospatial"])


@router.get("/geospatial/cells", summary="List H3 cells with environmental risk data")
def list_cells(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24, description="Time window in hours (None = all)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Return H3 hexagonal cells with aggregated risk data.

    Each cell includes centre coordinates, polygon GeoJSON, per-parameter
    aggregates and risk results (air pollution, heat stress, CSI).
    Results are paginated with ``limit`` and ``offset``.
    """
    cells = build_cell_risk_data(db, resolution=resolution, hours_back=hours_back)

    total = len(cells)
    items = list(cells.items())[offset : offset + limit]

    result_items = []
    for h3_cell, cell_data in items:
        result_items.append(
            {
                "h3_index": h3_cell,
                "resolution": cell_data["resolution"],
                "centre_lat": cell_data["centre_lat"],
                "centre_lng": cell_data["centre_lng"],
                "polygon": cell_data["polygon"],
                "parameters": cell_data["parameters"],
                "air_pollution_risk": cell_data["air_pollution_risk"],
                "heat_stress_risk": cell_data["heat_stress_risk"],
                "compound_stress": cell_data["compound_stress"],
                "data_quality": cell_data["data_quality"],
            }
        )

    return {
        "ok": True,
        "data": {
            "cells": result_items,
            "total": total,
            "limit": limit,
            "offset": offset,
            "resolution": resolution,
        },
    }


@router.get(
    "/geospatial/cells/{h3_index}",
    summary="Get H3 cell detail with polygon and risk data",
)
def cell_detail(
    h3_index: str,
    db: Session = Depends(get_db),
):
    """Return detail for one H3 cell: centre, polygon GeoJSON, parameters,
    per-cell risk results."""
    if not validate_cell(h3_index):
        raise HTTPException(status_code=400, detail=f"Invalid H3 cell index: {h3_index!r}")

    cells = build_cell_risk_data(db, hours_back=None)
    cell = cells.get(h3_index)
    if cell is None:
        raise HTTPException(
            status_code=404, detail=f"No data available for H3 cell {h3_index}"
        )

    return {
        "ok": True,
        "data": {
            "h3_index": h3_index,
            "resolution": cell["resolution"],
            "centre_lat": cell["centre_lat"],
            "centre_lng": cell["centre_lng"],
            "polygon": cell["polygon"],
            "parameters": cell["parameters"],
            "air_pollution_risk": cell["air_pollution_risk"],
            "heat_stress_risk": cell["heat_stress_risk"],
            "compound_stress": cell["compound_stress"],
            "data_quality": cell["data_quality"],
        },
    }


__all__ = ["router"]
