"""Unit and API tests for Feature 1 (Location Monitoring) & Feature 7 (Recommendations).

Run with:
    python backend/tests/test_monitoring_and_recommendations.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from typing import Any
from unittest.mock import patch

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import create_app  # noqa: E402
from backend.app.models import DataSource, EnvironmentalObservation, Location  # noqa: E402
from backend.app.services.ingestion.ingestion_service import IngestionService  # noqa: E402
from backend.app.services.ingestion.normalizer import (  # noqa: E402
    records_from_open_meteo_air_quality_payload,
    records_from_open_meteo_current_payload,
)
from backend.app.services.recommendations import evaluate_recommendations  # noqa: E402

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
# Feature 1: Normalizers & Ingestion Integrity Tests
# ---------------------------------------------------------------------------

def test_open_meteo_current_normalizer():
    payload = {
        "current": {
            "time": "2026-12-05T06:30",
            "temperature_2m": 29.4,
            "relative_humidity_2m": 64,
            "apparent_temperature": 31.8,
            "rain": 0.0,
            "wind_speed_10m": 14.2,
            "uv_index": None,  # force fallback to hourly
        },
        "current_units": {
            "temperature_2m": "°C",
            "relative_humidity_2m": "%",
            "apparent_temperature": "°C",
            "rain": "mm",
            "wind_speed_10m": "km/h",
        },
        "hourly": {
            "time": ["2026-12-05T06:00", "2026-12-05T07:00"],
            "uv_index": [7.2, 8.1],
            "precipitation": [None, 1.0],
        },
    }
    recs = records_from_open_meteo_current_payload(payload, "open-meteo", latitude=12.9716, longitude=77.5946)
    by_p = {r["parameter_name"]: r for r in recs}
    check("current extracts temperature", by_p.get("temperature", {}).get("measured_value") == 29.4)
    check("current preserves zero rainfall", by_p.get("rainfall", {}).get("measured_value") == 0.0)
    check("current falls back to hourly uv_index", by_p.get("uv_index", {}).get("measured_value") == 7.2)
    check("current skips None precipitation", "precipitation" not in by_p)
    check("current tags MODELLED", by_p.get("temperature", {}).get("measurement_type") == "MODELLED")


def test_open_meteo_air_quality_normalizer():
    payload = {
        "current": {
            "time": "2026-12-05T06:00",
            "pm2_5": 42.5,
            "pm10": 78.0,
            "nitrogen_dioxide": 31.0,
            "carbon_monoxide": None,
            "ozone": 55.0,
        },
        "current_units": {
            "pm2_5": "µg/m³",
            "pm10": "µg/m³",
            "nitrogen_dioxide": "µg/m³",
            "carbon_monoxide": "µg/m³",
            "ozone": "µg/m³",
        },
    }
    recs = records_from_open_meteo_air_quality_payload(payload, "open-meteo-air-quality", latitude=12.9716, longitude=77.5946)
    by_p = {r["parameter_name"]: r for r in recs}
    check("aq extracts pm2.5", by_p.get("pm2.5", {}).get("measured_value") == 42.5)
    check("aq skips None co (not zero)", "co" not in by_p)
    check("aq measurement_type is MODELLED", by_p.get("pm2.5", {}).get("measurement_type") == "MODELLED")
    check(
        "aq source_name states model-based",
        "model" in (by_p.get("pm2.5", {}).get("source_metadata") or {}).get("source_name", "").lower(),
    )


class _FakeQuery:
    def __init__(self, session, model):
        self.session = session
        self.model = model
        self._filters = {}

    def filter_by(self, **kwargs):
        self._filters = kwargs
        return self

    def first(self):
        items = self.session.data_sources if self.model is DataSource else self.session.locations
        for obj in items:
            if all(getattr(obj, k, None) == v for k, v in self._filters.items()):
                return obj
        return None


class _FakeSession:
    def __init__(self):
        self.data_sources: list[DataSource] = []
        self.locations: list[Location] = []
        self.observations: list[EnvironmentalObservation] = []

    def query(self, model):
        return _FakeQuery(self, model)

    def add(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()
        if isinstance(obj, DataSource):
            self.data_sources.append(obj)
        elif isinstance(obj, Location):
            self.locations.append(obj)

    def flush(self):
        pass

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass

    def merge(self, obj):
        if isinstance(obj, EnvironmentalObservation):
            self.observations.append(obj)
        return obj


def test_persist_never_zeros_none_and_sets_geom():
    fake = _FakeSession()
    svc = IngestionService(session_factory=lambda: fake)
    records = [
        {
            "parameter_name": "pm2.5",
            "measured_value": None,  # MUST be skipped, not converted to 0.0
            "unit": "µg/m³",
            "observation_ts": "2026-12-05T06:00:00+00:00",
            "data_type": "modelled",
            "measurement_type": "MODELLED",
            "provider": "open-meteo-air-quality",
            "latitude": 12.9716,
            "longitude": 77.5946,
        },
        {
            "parameter_name": "rainfall",
            "measured_value": 0.0,  # Valid zero MUST be kept
            "unit": "mm",
            "observation_ts": "2026-12-05T06:00:00+00:00",
            "data_type": "modelled",
            "measurement_type": "MODELLED",
            "provider": "open-meteo",
            "latitude": 12.9716,
            "longitude": 77.5946,
        },
    ]
    count = asyncio.run(svc._persist(records))
    check("persist skips None and keeps 0.0", count == 1 and len(fake.observations) == 1)
    check("persisted observation is rainfall 0.0", fake.observations[0].parameter_name == "rainfall" and fake.observations[0].measured_value == 0.0)
    check("persisted measurement_type stored", fake.observations[0].additional_metadata.get("measurement_type") == "MODELLED")
    check("location geom populated", len(fake.locations) == 1 and "POINT(77.5946 12.9716)" in str(fake.locations[0].geom))


# ---------------------------------------------------------------------------
# Feature 7: Deterministic Rule Engine (Every Rule Tested)
# ---------------------------------------------------------------------------

def test_rule_combined_pollution_heat():
    res = evaluate_recommendations(
        {
            "pm2.5": 55.0,
            "pm10": 90.0,
            "no2": 30.0,
            "temperature": 36.0,
            "apparent_temperature": 38.0,
            "relative_humidity": 60.0,
            "uv_index": 4.0,
            "rainfall": 0.0,
            "wind_speed": 10.0,
        },
        air_risk_score=91.7,
        heat_risk_score=66.7,
        csi_score=79.2,
    )
    rules = res["rules_triggered"]
    check("combined rule triggered", "R_COMBINED_POLLUTION_HEAT" in rules)
    check("combined suppresses separate R_ELEVATED_PM25", "R_ELEVATED_PM25" not in rules)
    check("combined suppresses separate R_HIGH_TEMPERATURE", "R_HIGH_TEMPERATURE" not in rules)


def test_rule_elevated_pm25():
    res = evaluate_recommendations(
        {
            "pm2.5": 45.0,
            "pm10": 50.0,
            "no2": 20.0,
            "temperature": 24.0,
            "apparent_temperature": 24.0,
            "relative_humidity": 50.0,
            "uv_index": 3.0,
            "rainfall": 0.0,
            "wind_speed": 8.0,
        }
    )
    check("R_ELEVATED_PM25 triggered", "R_ELEVATED_PM25" in res["rules_triggered"])


def test_rule_elevated_other_air_pollution():
    res = evaluate_recommendations(
        {
            "pm2.5": 12.0,
            "pm10": 120.0,
            "no2": 20.0,
            "temperature": 24.0,
            "apparent_temperature": 24.0,
            "relative_humidity": 50.0,
            "uv_index": 3.0,
            "rainfall": 0.0,
            "wind_speed": 8.0,
        }
    )
    check("R_ELEVATED_AIR_POLLUTION triggered for high PM10", "R_ELEVATED_AIR_POLLUTION" in res["rules_triggered"])


def test_rule_high_heat_humidity():
    res = evaluate_recommendations(
        {
            "pm2.5": 10.0,
            "pm10": 20.0,
            "no2": 15.0,
            "temperature": 34.0,
            "apparent_temperature": 39.0,
            "relative_humidity": 78.0,
            "uv_index": 4.0,
            "rainfall": 0.0,
            "wind_speed": 5.0,
        }
    )
    check("R_HIGH_HEAT_HUMIDITY triggered", "R_HIGH_HEAT_HUMIDITY" in res["rules_triggered"])


def test_rule_high_temperature():
    res = evaluate_recommendations(
        {
            "pm2.5": 10.0,
            "pm10": 20.0,
            "no2": 15.0,
            "temperature": 35.0,
            "apparent_temperature": 36.0,
            "relative_humidity": 35.0,
            "uv_index": 4.0,
            "rainfall": 0.0,
            "wind_speed": 10.0,
        }
    )
    check("R_HIGH_TEMPERATURE triggered", "R_HIGH_TEMPERATURE" in res["rules_triggered"])


def test_rule_high_uv():
    res = evaluate_recommendations(
        {
            "pm2.5": 10.0,
            "pm10": 20.0,
            "no2": 15.0,
            "temperature": 25.0,
            "apparent_temperature": 25.0,
            "relative_humidity": 45.0,
            "uv_index": 8.5,
            "rainfall": 0.0,
            "wind_speed": 10.0,
        }
    )
    check("R_HIGH_UV triggered", "R_HIGH_UV" in res["rules_triggered"])


def test_rule_heavy_rainfall_and_high_wind():
    res = evaluate_recommendations(
        {
            "pm2.5": 8.0,
            "pm10": 15.0,
            "no2": 10.0,
            "temperature": 22.0,
            "apparent_temperature": 22.0,
            "relative_humidity": 85.0,
            "uv_index": 1.0,
            "rainfall": 15.0,
            "wind_speed": 48.0,
        }
    )
    check("R_HEAVY_RAINFALL triggered", "R_HEAVY_RAINFALL" in res["rules_triggered"])
    check("R_HIGH_WIND triggered", "R_HIGH_WIND" in res["rules_triggered"])


def test_rule_low_stress_normal_and_partial_data():
    normal = evaluate_recommendations(
        {
            "pm2.5": 8.0,
            "pm10": 18.0,
            "no2": 12.0,
            "temperature": 24.0,
            "apparent_temperature": 24.0,
            "relative_humidity": 50.0,
            "uv_index": 3.0,
            "rainfall": 0.0,
            "wind_speed": 10.0,
        }
    )
    check("R_LOW_STRESS_NORMAL triggered when all clear", normal["rules_triggered"] == ["R_LOW_STRESS_NORMAL"])

    empty = evaluate_recommendations({})
    check("empty metrics do not trigger R_LOW_STRESS_NORMAL", "R_LOW_STRESS_NORMAL" not in empty["rules_triggered"])
    check("empty metrics trigger R_PARTIAL_DATA_NOTICE", "R_PARTIAL_DATA_NOTICE" in empty["rules_triggered"])


# ---------------------------------------------------------------------------
# API Endpoint Tests (Swagger, Validation, Mocked Monitoring Endpoint)
# ---------------------------------------------------------------------------

def test_api_validation_and_swagger():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    # Coordinate validation
    bad_resp = client.post("/api/v1/monitoring/location", json={"latitude": 99.0, "longitude": 77.5})
    check("monitoring invalid latitude -> 422", bad_resp.status_code == 422)

    bad_lon = client.post("/api/v1/monitoring/location", json={"latitude": 12.9, "longitude": -200.0})
    check("monitoring invalid longitude -> 422", bad_lon.status_code == 422)

    # Recommendation evaluate endpoint
    rec_resp = client.post(
        "/api/v1/recommendations/evaluate",
        json={"metrics": {"temperature": 34.0, "relative_humidity": 75.0, "uv_index": 7.0}},
    )
    check("recommendations/evaluate -> 200", rec_resp.status_code == 200)
    rec_body = rec_resp.json()
    check("recommendations/evaluate has rule_id", "R_HIGH_HEAT_HUMIDITY" in rec_body["data"]["rules_triggered"])
    check("recommendations/evaluate has R_HIGH_UV", "R_HIGH_UV" in rec_body["data"]["rules_triggered"])

    # OpenAPI Swagger docs
    openapi = client.get("/openapi.json")
    check("openapi -> 200", openapi.status_code == 200)
    paths = openapi.json()["paths"]
    check("openapi has /api/v1/monitoring/location", "/api/v1/monitoring/location" in paths)
    check("openapi has /api/v1/monitoring/latest", "/api/v1/monitoring/latest" in paths)
    check("openapi has /api/v1/recommendations/evaluate", "/api/v1/recommendations/evaluate" in paths)


def test_monitoring_location_mocked_upstream():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    async def fake_ingest(self, latitude: float, longitude: float) -> dict[str, Any]:
        return {
            "latitude": latitude,
            "longitude": longitude,
            "weather_records": [
                {
                    "parameter_name": "temperature",
                    "measured_value": 33.5,
                    "unit": "°C",
                    "observation_ts": "2026-12-05T06:00:00+00:00",
                    "data_type": "modelled",
                    "measurement_type": "MODELLED",
                    "provider": "open-meteo",
                    "source_metadata": {"source_name": "Open-Meteo Weather (NWP model)"},
                },
                {
                    "parameter_name": "apparent_temperature",
                    "measured_value": 36.2,
                    "unit": "°C",
                    "observation_ts": "2026-12-05T06:00:00+00:00",
                    "data_type": "modelled",
                    "measurement_type": "MODELLED",
                    "provider": "open-meteo",
                    "source_metadata": {"source_name": "Open-Meteo Weather (NWP model)"},
                },
                {
                    "parameter_name": "relative_humidity",
                    "measured_value": 65.0,
                    "unit": "%",
                    "observation_ts": "2026-12-05T06:00:00+00:00",
                    "data_type": "modelled",
                    "measurement_type": "MODELLED",
                    "provider": "open-meteo",
                    "source_metadata": {"source_name": "Open-Meteo Weather (NWP model)"},
                },
                {
                    "parameter_name": "wind_speed",
                    "measured_value": 10.8,
                    "unit": "km/h",
                    "observation_ts": "2026-12-05T06:00:00+00:00",
                    "data_type": "modelled",
                    "measurement_type": "MODELLED",
                    "provider": "open-meteo",
                    "source_metadata": {"source_name": "Open-Meteo Weather (NWP model)"},
                },
            ],
            "air_quality_records": [
                {
                    "parameter_name": "pm2.5",
                    "measured_value": 42.0,
                    "unit": "µg/m³",
                    "observation_ts": "2026-12-05T06:00:00+00:00",
                    "data_type": "modelled",
                    "measurement_type": "MODELLED",
                    "provider": "open-meteo-air-quality",
                    "source_metadata": {"source_name": "Open-Meteo Air Quality (CAMS model-based, not official sensor)"},
                }
            ],
            "new_observations": 5,
            "errors": {},
        }

    with patch.object(IngestionService, "ingest_location_monitoring", fake_ingest):
        resp = client.post("/api/v1/monitoring/location", json={"latitude": 12.9716, "longitude": 77.5946})

    check("monitoring/location mocked -> 200", resp.status_code == 200)
    data = resp.json()["data"]
    check("monitoring returns h3_index", bool(data.get("h3_index")))
    check("weather temperature available", data["weather"]["temperature"]["value"] == 33.5)
    check("missing rainfall is None + unavailable", data["weather"]["rainfall"]["value"] is None and data["weather"]["rainfall"]["status"] == "unavailable")
    check("air quality pm2.5 is MODELLED", data["air_quality"]["pm2.5"]["measurement_type"] == "MODELLED")
    check("backend computed CSI", data["risk"]["compound_stress"]["csi"] is not None)
    check("coordinated recommendations returned", len(data["recommendations"]["recommendations"]) >= 1)


def main() -> bool:
    test_open_meteo_current_normalizer()
    test_open_meteo_air_quality_normalizer()
    test_persist_never_zeros_none_and_sets_geom()
    test_rule_combined_pollution_heat()
    test_rule_elevated_pm25()
    test_rule_elevated_other_air_pollution()
    test_rule_high_heat_humidity()
    test_rule_high_temperature()
    test_rule_high_uv()
    test_rule_heavy_rainfall_and_high_wind()
    test_rule_low_stress_normal_and_partial_data()
    test_api_validation_and_swagger()
    test_monitoring_location_mocked_upstream()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
