"""API v1 geospatial routes (Phase 5 + Feature 3 H3 Risk Map).

Mounted under ``/api/v1``.
Provides H3 hexagonal cell polygons with environmental risk data:
- GET /geospatial/cells — list cells with risk data (paginated, optional lat/lng nearby ring)
- GET /geospatial/cells/geojson — GeoJSON FeatureCollection for Leaflet map rendering
- GET /geospatial/cells/{h3_index} — single cell detail
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.schemas.geospatial import (
    CellDetailResponse,
    CellListResponse,
    GeoJSONFeature,
    GeoJSONFeatureCollection,
)
from backend.app.services.geospatial.h3_service import (
    DEFAULT_RESOLUTION,
    validate_cell,
)
from backend.app.services.geospatial.cell_service import (
    build_cell_risk_data,
    build_nearby_cell_risk_data,
)

router = APIRouter(tags=["geospatial"])


def _serialize_cell(h3_cell: str, cell_data: dict) -> dict:
    return {
        "h3_index": h3_cell,
        "resolution": cell_data["resolution"],
        "centre_lat": cell_data["centre_lat"],
        "centre_lng": cell_data["centre_lng"],
        "polygon": cell_data["polygon"],
        "parameters": cell_data["parameters"],
        "air_pollution_risk": cell_data["air_pollution_risk"],
        "heat_stress_risk": cell_data["heat_stress_risk"],
        "compound_stress": cell_data["compound_stress"],
        "readiness_status": cell_data.get("readiness_status", "insufficient_data"),
        "sources": cell_data.get("sources", []),
        "missing_reasons": cell_data.get("missing_reasons", []),
        "newest_ts": cell_data.get("newest_ts"),
        "data_quality": cell_data["data_quality"],
    }


@router.get(
    "/geospatial/cells",
    response_model=CellListResponse,
    summary="List H3 cells with environmental risk data",
)
def list_cells(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24, description="Time window in hours (None = all)"),
    latitude: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Optional center latitude for nearby H3 ring"),
    longitude: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Optional center longitude for nearby H3 ring"),
    k_ring: int = Query(1, ge=0, le=3, description="H3 neighbour ring radius when latitude & longitude are supplied"),
    snapshot: bool = Query(False, description="When true, read only latest stored snapshot batches per location"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Return H3 hexagonal cells with aggregated risk data, readiness status,
    sources, and missing reasons. If ``latitude`` and ``longitude`` are both
    provided, returns the center cell and its nearby ``k_ring`` neighbours."""
    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude must be provided together.",
        )

    if latitude is not None and longitude is not None:
        cells = build_nearby_cell_risk_data(
            db,
            latitude=latitude,
            longitude=longitude,
            resolution=resolution,
            k_ring=k_ring,
            hours_back=hours_back,
            snapshot_only=snapshot,
        )
    else:
        cells = build_cell_risk_data(
            db,
            resolution=resolution,
            hours_back=hours_back,
            snapshot_only=snapshot,
        )

    total = len(cells)
    items = list(cells.items())[offset : offset + limit]
    result_items = [_serialize_cell(h3_cell, cell_data) for h3_cell, cell_data in items]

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
    "/geospatial/cells/geojson",
    response_model=GeoJSONFeatureCollection,
    summary="Return H3 cells as a GeoJSON FeatureCollection",
)
def cells_geojson(
    resolution: int = Query(DEFAULT_RESOLUTION, ge=0, le=15),
    hours_back: Optional[int] = Query(24, description="Time window in hours (None = all)"),
    latitude: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Optional center latitude for nearby H3 ring"),
    longitude: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Optional center longitude for nearby H3 ring"),
    k_ring: int = Query(1, ge=0, le=3, description="H3 neighbour ring radius when coordinates are supplied"),
    snapshot: bool = Query(False, description="When true, read only latest stored snapshot batches per location"),
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """Return H3 cells formatted as a standard GeoJSON FeatureCollection for
    Leaflet rendering, including readiness_status, sources, and missing_reasons."""
    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude must be provided together.",
        )

    if latitude is not None and longitude is not None:
        cells = build_nearby_cell_risk_data(
            db,
            latitude=latitude,
            longitude=longitude,
            resolution=resolution,
            k_ring=k_ring,
            hours_back=hours_back,
            snapshot_only=snapshot,
        )
    else:
        cells = build_cell_risk_data(
            db,
            resolution=resolution,
            hours_back=hours_back,
            snapshot_only=snapshot,
        )

    features = []
    for h3_cell, cell_data in list(cells.items())[:limit]:
        poly = cell_data["polygon"]
        props = {
            "h3_index": h3_cell,
            "resolution": cell_data["resolution"],
            "centre_lat": cell_data["centre_lat"],
            "centre_lng": cell_data["centre_lng"],
            "parameters": cell_data["parameters"],
            "air_pollution_risk": cell_data["air_pollution_risk"],
            "heat_stress_risk": cell_data["heat_stress_risk"],
            "compound_stress": cell_data["compound_stress"],
            "readiness_status": cell_data.get("readiness_status", "insufficient_data"),
            "sources": cell_data.get("sources", []),
            "missing_reasons": cell_data.get("missing_reasons", []),
            "newest_ts": cell_data.get("newest_ts"),
            "data_quality": cell_data["data_quality"],
        }
        features.append(GeoJSONFeature(geometry=poly["geometry"], properties=props))

    return GeoJSONFeatureCollection(
        features=features,
        metadata={
            "resolution": resolution,
            "total": len(features),
            "hours_back": hours_back,
        },
    )


@router.get(
    "/geospatial/cells/{h3_index}",
    response_model=CellDetailResponse,
    summary="Get H3 cell detail with polygon and risk data",
)
def cell_detail(
    h3_index: str,
    db: Session = Depends(get_db),
):
    """Return detail for one H3 cell: centre, polygon GeoJSON, parameters,
    per-cell risk results, readiness status, sources, and missing reasons."""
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
        "data": _serialize_cell(h3_index, cell),
    }


__all__ = ["router"]
