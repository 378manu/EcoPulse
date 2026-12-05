"""Tests for Delhi Open-Meteo collection script and snapshot read endpoints.

All HTTP calls are mocked — zero live Open-Meteo requests are issued during tests.

Run with:
    python backend/tests/test_collect_delhi.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import create_app  # noqa: E402
from backend.app.models import EnvironmentalObservation, Location  # noqa: E402
from backend.app.services.geospatial.h3_service import DEFAULT_RESOLUTION, latlng_to_cell  # noqa: E402
from backend.app.services.ingestion.base import DataType, IngestionError, ProviderResult  # noqa: E402
from backend.app.services.ingestion.open_meteo import (  # noqa: E402
    OpenMeteoAirQualityProvider,
    OpenMeteoProvider,
)
from backend.database import SessionLocal  # noqa: E402
from backend.scripts.collect_delhi import collect_delhi_snapshots  # noqa: E402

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


def _write_temp_locations(entries: list[dict[str, Any]]) -> str:
    fd, path = tempfile.mkstemp(prefix="delhi_test_locs_", suffix=".json")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f)
    return path


def _cleanup_test_rows(loc_names: list[str], collected_at: datetime) -> None:
    session = SessionLocal()
    try:
        locs = session.query(Location).filter(Location.name.in_(loc_names)).all()
        loc_ids = [loc.id for loc in locs]
        if loc_ids:
            session.query(EnvironmentalObservation).filter(
                EnvironmentalObservation.location_id.in_(loc_ids),
                EnvironmentalObservation.collected_at == collected_at,
            ).delete(synchronize_session=False)
            session.commit()
            for loc in locs:
                remaining = (
                    session.query(EnvironmentalObservation)
                    .filter_by(location_id=loc.id)
                    .count()
                )
                if remaining == 0:
                    session.delete(loc)
            session.commit()
    finally:
        session.close()


def test_collection_stores_metadata_nulls_and_deduplicates():
    tag = uuid.uuid4().hex[:8]
    loc_a = f"Test Delhi A {tag}"
    loc_b = f"Test Delhi B {tag}"
    collected_ts = datetime(2026, 2, 1, 8, 15, int(tag[:2], 16) % 60, int(tag[2:6], 16), tzinfo=timezone.utc)

    test_lat_a, test_lon_a = 28.6123, 77.2223
    test_lat_b, test_lon_b = 28.5911, 77.0511

    locs_path = _write_temp_locations(
        [
            {"id": f"a_{tag}", "name": loc_a, "district": "Test", "latitude": test_lat_a, "longitude": test_lon_a},
            {"id": f"b_{tag}", "name": loc_b, "district": "Test", "latitude": test_lat_b, "longitude": test_lon_b},
        ]
    )

    class MockWeatherProvider(OpenMeteoProvider):
        async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
            if abs(latitude - test_lat_b) < 1e-4:
                raise IngestionError("Simulated weather failure", provider="open-meteo", status_code=503)
            payload = {
                "current": {
                    "time": "2026-02-01T08:00",
                    "temperature_2m": 24.5,
                    "relative_humidity_2m": 58,
                    "apparent_temperature": 25.1,
                    "precipitation": None,  # missing field -> must store NULL, never 0
                    "rain": 0.0,
                    "wind_speed_10m": 9.4,
                    "wind_direction_10m": 290,
                    "surface_pressure": 1015.2,
                    "uv_index": None,  # missing field -> must store NULL
                }
            }
            return ProviderResult(
                provider=self.spec.name,
                provider_version="1.0",
                data_type=DataType.MODELLED,
                payload=payload,
                latitude=latitude,
                longitude=longitude,
                observation_ts="2026-02-01T08:00Z",
                source_url=self.spec.api_url,
            )

    class MockAQProvider(OpenMeteoAirQualityProvider):
        async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
            if abs(latitude - test_lat_b) < 1e-4:
                raise IngestionError("Simulated AQ failure", provider="open-meteo-air-quality", status_code=503)
            payload = {
                "current": {
                    "time": "2026-02-01T08:00",
                    "pm2_5": 112.5,
                    "pm10": None,  # missing field -> NULL
                    "nitrogen_dioxide": 41.0,
                    "carbon_monoxide": 650.0,
                    "ozone": 32.0,
                    "sulphur_dioxide": 14.0,
                }
            }
            return ProviderResult(
                provider=self.spec.name,
                provider_version="1.0",
                data_type=DataType.MODELLED,
                payload=payload,
                latitude=latitude,
                longitude=longitude,
                observation_ts="2026-02-01T08:00Z",
                source_url=self.spec.api_url,
            )

    try:
        # 1. Dry-run writes nothing to database
        dry_summary = asyncio.run(
            collect_delhi_snapshots(
                dry_run=True,
                locations_file=locs_path,
                collected_at=collected_ts,
                weather_provider_cls=MockWeatherProvider,
                aq_provider_cls=MockAQProvider,
            )
        )
        check("dry-run attempts 2 locations", dry_summary["locations_attempted"] == 2)
        check("dry-run writes 0 DB rows", dry_summary["rows_stored"] == 0)
        check("dry-run prepares rows for valid location", dry_summary["rows_prepared"] == 15)
        check("dry-run records failed location calls", len(dry_summary["failures"]) == 2)

        session = SessionLocal()
        try:
            count_after_dry = (
                session.query(EnvironmentalObservation)
                .filter(EnvironmentalObservation.collected_at == collected_ts)
                .count()
            )
        finally:
            session.close()
        check("DB untouched after dry-run", count_after_dry == 0)

        # 2. Live DB write with mocked Open-Meteo (one location fails, one succeeds)
        live_summary = asyncio.run(
            collect_delhi_snapshots(
                dry_run=False,
                locations_file=locs_path,
                collected_at=collected_ts,
                weather_provider_cls=MockWeatherProvider,
                aq_provider_cls=MockAQProvider,
            )
        )
        check("failed location skipped, 1 location stored", live_summary["locations_stored"] == 1)
        check("15 normalized rows stored (9 weather + 6 AQ)", live_summary["rows_stored"] == 15)
        check("2 call failures logged for failed location", len(live_summary["failures"]) == 2)

        session = SessionLocal()
        try:
            loc_row = session.query(Location).filter_by(name=loc_a).first()
            check("Location row stored with name", loc_row is not None and loc_row.name == loc_a)
            expected_h3 = latlng_to_cell(test_lat_a, test_lon_a, DEFAULT_RESOLUTION)

            obs_rows = (
                session.query(EnvironmentalObservation)
                .filter_by(location_id=loc_row.id, collected_at=collected_ts)
                .all()
            )
            check("DB holds 15 rows for loc_a batch", len(obs_rows) == 15)

            by_param = {o.parameter_name: o for o in obs_rows}
            check("H3 cell stored on row", by_param["temperature"].h3_cell == expected_h3)
            check("collected_at UTC stored on row", by_param["temperature"].collected_at == collected_ts)
            check("measurement_type MODELLED stored", by_param["pm2.5"].measurement_type == "MODELLED")
            check("unit stored on pm2.5", by_param["pm2.5"].unit == "µg/m³")
            check("missing uv_index stored as None (not 0)", by_param["uv_index"].measured_value is None)
            check("missing precipitation stored as None (not 0)", by_param["precipitation"].measured_value is None)
            check("missing pm10 stored as None (not 0)", by_param["pm10"].measured_value is None)
            check("valid rain 0.0 preserved as 0.0", by_param["rainfall"].measured_value == 0.0)
        finally:
            session.close()

        # 3. Running twice with the same collected_at creates 0 duplicate rows
        rerun_summary = asyncio.run(
            collect_delhi_snapshots(
                dry_run=False,
                locations_file=locs_path,
                collected_at=collected_ts,
                weather_provider_cls=MockWeatherProvider,
                aq_provider_cls=MockAQProvider,
            )
        )
        check("re-run creates 0 duplicate rows", rerun_summary["rows_stored"] == 0)
        check("re-run stores 0 duplicate locations", rerun_summary["locations_stored"] == 0)

        # 4. Snapshot API endpoint returns stored readings & handles missing location cleanly
        app = create_app()
        client = TestClient(app, raise_server_exceptions=False)

        resp_ok = client.get("/api/v1/monitoring/snapshot", params={"location_name": loc_a})
        check("GET /monitoring/snapshot stored -> 200", resp_ok.status_code == 200)
        data_ok = resp_ok.json()["data"]
        check("snapshot mode tagged", data_ok["data_source_mode"] == "snapshot")
        check("has_snapshot true", data_ok["has_snapshot"] is True)
        check("pm2.5 loaded from DB snapshot", data_ok["air_quality"]["pm2.5"]["value"] == 112.5)
        check("missing uv_index is unavailable + None", data_ok["weather"]["uv_index"]["status"] == "unavailable" and data_ok["weather"]["uv_index"]["value"] is None)
        check("missing pm10 is unavailable + None", data_ok["air_quality"]["pm10"]["status"] == "unavailable" and data_ok["air_quality"]["pm10"]["value"] is None)

        resp_missing = client.get("/api/v1/monitoring/snapshot", params={"location_name": f"Missing {tag}", "latitude": 28.99, "longitude": 77.99})
        check("GET /monitoring/snapshot missing -> 200", resp_missing.status_code == 200)
        data_missing = resp_missing.json()["data"]
        check("missing snapshot has_snapshot=False", data_missing["has_snapshot"] is False)
        check("missing snapshot message matches", data_missing["snapshot_message"] == "No snapshot for this location")
        check("missing snapshot temp is None (never 0)", data_missing["weather"]["temperature"]["value"] is None)
    finally:
        _cleanup_test_rows([loc_a, loc_b], collected_ts)
        Path(locs_path).unlink(missing_ok=True)


def run_all() -> bool:
    test_collection_stores_metadata_nulls_and_deduplicates()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    ok = run_all()
    sys.exit(0 if ok else 1)
