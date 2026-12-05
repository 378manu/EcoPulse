"""Unit and API tests for Feature 3 (H3 Risk Map) and Feature 4 (CSI Prototype).

Run with:
    python backend/tests/test_geospatial_and_csi.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import create_app  # noqa: E402
from backend.app.services.aggregation import CellAggregation  # noqa: E402
from backend.app.services.geospatial.cell_service import (  # noqa: E402
    build_nearby_cell_risk_data,
)
from backend.app.services.geospatial.h3_service import (  # noqa: E402
    cell_to_geojson,
    cell_to_latlng,
    get_resolution,
    latlng_to_cell,
)
from backend.app.services.risk.compound_stress import (  # noqa: E402
    CSI_LABEL,
    METHODOLOGY_VERSION,
    calculate_csi,
)
from backend.app.services.risk.heat_stress import calculate_heat_stress_risk  # noqa: E402
from backend.app.services.risk.pollution_risk import (  # noqa: E402
    CPCB_THRESHOLDS_24H,
    WHO_THRESHOLDS_24H,
    calculate_air_pollution_risk,
)

passed = 0
failed = 0


def check(name: str, cond: bool) -> None:
    global passed, failed
    if cond:
        print(f"PASS  {name}")
        passed += 1
    else:
        print(f"FAIL  {name}")
        failed += 1


# ---------------------------------------------------------------------------
# Feature 4: Config-driven CSI Prototype Tests
# ---------------------------------------------------------------------------

def test_risk_thresholds_config_loaded():
    cfg_path = Path(repo_root) / "backend" / "app" / "config" / "risk_thresholds.json"
    check("risk_thresholds.json exists", cfg_path.exists())
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    check("CPCB pm25 matches config", CPCB_THRESHOLDS_24H["pm25"] == cfg["air_pollution"]["cpcb_thresholds_24h"]["pm25"])
    check("WHO pm25 matches config", WHO_THRESHOLDS_24H["pm25"] == cfg["air_pollution"]["who_thresholds_24h"]["pm25"])
    check("CSI version is csi-prototype-v1", METHODOLOGY_VERSION == "csi-prototype-v1")
    check("CSI label matches requirement", CSI_LABEL == "Prototype index. Not a validated or medical score.")


def test_csi_known_inputs_and_expected_outputs():
    # Air: PM2.5 = 45 µg/m³ against CPCB 60.0 -> 45/60 * 100 = 75.0
    air = calculate_air_pollution_risk({"pm2.5": {"mean": 45.0, "unit": "µg/m³", "count": 1}})
    check("air known input 45 -> 75.0", abs(air["overall_score"] - 75.0) < 0.01)

    # Heat: 2 of 4 flags triggered (temp 37 > 35, rh 85 > 80, apparent 33 <= 35, wind 2) -> 50.0
    heat = calculate_heat_stress_risk(
        {
            "temperature": {"mean": 37.0, "unit": "°C", "count": 1},
            "relative_humidity": {"mean": 85.0, "unit": "%", "count": 1},
            "apparent_temperature": {"mean": 33.0, "unit": "°C", "count": 1},
            "wind_speed": {"mean": 2.0, "unit": "m/s", "count": 1},
        }
    )
    check("heat known input 2/4 -> 50.0", abs(heat["overall_score"] - 50.0) < 0.01)

    # CSI = 0.5 * 75.0 + 0.5 * 50.0 = 62.5 (High)
    csi = calculate_csi(air, heat)
    check("csi valid True", csi["valid"] is True)
    check("csi known output 62.5", abs(csi["csi"] - 62.5) < 0.01)
    check("csi category High", csi["category"] == "High")
    check("csi includes methodology_version", csi["methodology_version"] == "csi-prototype-v1")
    check("csi includes prototype label", csi["label"] == "Prototype index. Not a validated or medical score.")


def test_csi_null_when_component_missing():
    air_only = calculate_air_pollution_risk({"pm2.5": {"mean": 30.0, "unit": "µg/m³", "count": 1}})
    csi_no_heat = calculate_csi(air_only, None)
    check("csi is None when heat missing", csi_no_heat["csi"] is None and csi_no_heat["valid"] is False)
    check("csi invalid still has methodology_version", csi_no_heat["methodology_version"] == "csi-prototype-v1")

    heat_only = calculate_heat_stress_risk(
        {
            "temperature": {"mean": 36.0, "unit": "°C", "count": 1},
            "relative_humidity": {"mean": 85.0, "unit": "%", "count": 1},
            "apparent_temperature": {"mean": 38.0, "unit": "°C", "count": 1},
        }
    )
    csi_no_air = calculate_csi(None, heat_only)
    check("csi is None when air missing", csi_no_air["csi"] is None and csi_no_air["valid"] is False)


# ---------------------------------------------------------------------------
# Feature 3: Nearby H3 Cells & GeoJSON Tests
# ---------------------------------------------------------------------------

def _make_agg(cell: str, param: str, val: float, unit: str, provider: str, m_type: str) -> CellAggregation:
    now = datetime.now(timezone.utc)
    return CellAggregation(
        h3_cell=cell,
        parameter_name=param,
        resolution=7,
        centre_lat=12.9716,
        centre_lng=77.5946,
        mean=val,
        median=val,
        minimum=val,
        maximum=val,
        count=1,
        oldest_ts=now,
        newest_ts=now,
        data_sources=["src-1"],
        quality_statuses=["raw"],
        units=[unit],
        source_provider_map={"src-1": provider},
        measurement_types=[m_type],
    )


def test_build_nearby_cells_marks_empty_as_insufficient_data():
    lat, lng = 12.9716, 77.5946
    center_cell = latlng_to_cell(lat, lng, 7)
    mock_aggs = {
        center_cell: {
            "pm2.5": _make_agg(center_cell, "pm2.5", 30.0, "µg/m³", "open-meteo-air-quality", "MODELLED"),
            "temperature": _make_agg(center_cell, "temperature", 36.0, "°C", "open-meteo", "MODELLED"),
            "relative_humidity": _make_agg(center_cell, "relative_humidity", 82.0, "%", "open-meteo", "MODELLED"),
            "apparent_temperature": _make_agg(center_cell, "apparent_temperature", 39.0, "°C", "open-meteo", "MODELLED"),
        }
    }
    with patch("backend.app.services.geospatial.cell_service.aggregate_observations", return_value=mock_aggs):
        cells = build_nearby_cell_risk_data(None, lat, lng, resolution=7, k_ring=1)

    check("k_ring=1 returns 7 H3 cells", len(cells) == 7)
    center = cells[center_cell]
    check("center cell readiness is sufficient", center["readiness_status"] == "sufficient")
    check("center cell has CSI", center["compound_stress"] is not None and center["compound_stress"]["csi"] is not None)
    check("center cell carries MODELLED source", any(s["measurement_type"] == "MODELLED" for s in center["sources"]))

    empty_neighbours = [c for cid, c in cells.items() if cid != center_cell]
    check("6 empty neighbours marked insufficient_data", all(c["readiness_status"] == "insufficient_data" for c in empty_neighbours))
    check("empty neighbours have null CSI and missing_reasons", all(c["compound_stress"] is None and len(c["missing_reasons"]) > 0 for c in empty_neighbours))


def test_geojson_endpoint_and_swagger():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    # Validation: only one coordinate passed -> 400
    bad = client.get("/api/v1/geospatial/cells/geojson?latitude=12.9716")
    check("geojson partial coords -> 400", bad.status_code == 400)

    # Nearby cells GeoJSON with real DB
    resp = client.get("/api/v1/geospatial/cells/geojson?latitude=12.9716&longitude=77.5946&k_ring=1")
    check("geojson nearby -> 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("geojson type is FeatureCollection", body.get("type") == "FeatureCollection")
        features = body.get("features", [])
        check("geojson has 7 res-7 cells for k_ring=1", len(features) == 7)
        first_props = features[0]["properties"]
        check("feature has readiness_status", "readiness_status" in first_props)
        check("feature has missing_reasons", "missing_reasons" in first_props)
        check("feature has sources", "sources" in first_props)

    openapi = client.get("/openapi.json")
    check("openapi -> 200", openapi.status_code == 200)
    paths = openapi.json()["paths"]
    check("openapi documents /api/v1/geospatial/cells/geojson", "/api/v1/geospatial/cells/geojson" in paths)


def test_h3_latlng_order_and_geojson_coords():
    lat, lng = 12.9716, 77.5946
    cell = latlng_to_cell(lat, lng, 7)
    check("known location resolves to res 7", get_resolution(cell) == 7)
    c_lat, c_lng = cell_to_latlng(cell)
    check("cell_to_latlng returns (lat~12.97, lng~77.59)", 12.0 < c_lat < 14.0 and 77.0 < c_lng < 78.5)

    feature = cell_to_geojson(cell)
    ring = feature["geometry"]["coordinates"][0]
    check("GeoJSON feature is Polygon", feature["geometry"]["type"] == "Polygon")
    check("GeoJSON ring is closed (7 vertices, first == last)", len(ring) == 7 and ring[0] == ring[-1])
    check(
        "GeoJSON polygon vertices are [lng, lat] order",
        all(77.0 < pt[0] < 78.5 and 12.0 < pt[1] < 14.0 for pt in ring),
    )


def main() -> bool:
    test_risk_thresholds_config_loaded()
    test_csi_known_inputs_and_expected_outputs()
    test_csi_null_when_component_missing()
    test_build_nearby_cells_marks_empty_as_insufficient_data()
    test_geojson_endpoint_and_swagger()
    test_h3_latlng_order_and_geojson_coords()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
