"""Collect real Open-Meteo weather and air quality snapshots for Delhi locations.

Usage:
    python backend/scripts/collect_delhi.py --dry-run
    python backend/scripts/collect_delhi.py

Strict data integrity:
- Reuses OpenMeteoProvider, OpenMeteoAirQualityProvider, existing normalizers,
  and h3_service.latlng_to_cell (resolution 7).
- Stores ONLY values returned by Open-Meteo at collection time.
- Missing fields are stored as NULL in PostgreSQL (never 0 or guessed values).
- Uses an explicit timeout and 1 retry per HTTP call; failed calls are logged
  and skipped without stopping the remaining locations.
- Does not call the Gemini API or hardcode API keys.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

# Ensure repository root is importable when invoked as `python backend/scripts/collect_delhi.py`
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.app.models import DataSource, EnvironmentalObservation, Location  # noqa: E402
from backend.app.services.geospatial.h3_service import DEFAULT_RESOLUTION, latlng_to_cell  # noqa: E402
from backend.app.services.ingestion.base import IngestionError  # noqa: E402
from backend.app.services.ingestion.normalizer import (  # noqa: E402
    OME_AIR_QUALITY_PARAMETERS,
    OME_OPEN_PARAMETERS,
    normalize_timestamp,
    records_from_open_meteo_air_quality_payload,
    records_from_open_meteo_current_payload,
)
from backend.app.services.ingestion.open_meteo import (  # noqa: E402
    OpenMeteoAirQualityProvider,
    OpenMeteoProvider,
)
from backend.database import SessionLocal  # noqa: E402

logger = logging.getLogger("collect_delhi")

DEFAULT_LOCATIONS_FILE = os.path.join(
    REPO_ROOT, "backend", "app", "data", "delhi_locations.json"
)
DEFAULT_TIMEOUT_SECONDS = 12.0


async def _fetch_json_with_single_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: Optional[dict] = None,
    headers: Optional[dict] = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Perform an HTTP GET returning JSON with explicit timeout and 1 retry."""
    last_error: Optional[Exception] = None
    for attempt in range(2):  # initial try + 1 retry
        try:
            response = await client.get(
                url,
                params=params,
                headers=headers or {},
                timeout=timeout,
            )
            if response.status_code >= 400:
                raise IngestionError(
                    f"HTTP {response.status_code}",
                    provider=url,
                    status_code=response.status_code,
                )
            try:
                return response.json()
            except ValueError as exc:
                raise IngestionError("Invalid JSON response", provider=url) from exc
        except IngestionError as exc:
            last_error = exc
            if exc.status_code in (400, 401, 403, 404, 429):
                raise
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as exc:
            last_error = IngestionError(f"Request failed: {exc}", provider=url)
        if attempt == 0:
            logger.warning("Retrying %s after failure: %s", url, last_error)
            await asyncio.sleep(0.5)
    raise last_error or IngestionError("Request failed", provider=url)


class SnapshotOpenMeteoWeather(OpenMeteoProvider):
    """OpenMeteoProvider configured with bounded timeout and single retry."""

    def __init__(
        self,
        *,
        client: Optional[httpx.AsyncClient] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ):
        super().__init__(timeout=timeout)
        self._client = client

    async def get_json(
        self, url: str, *, params: Optional[dict] = None, headers: Optional[dict] = None
    ) -> dict[str, Any]:
        merged = self._merge_headers(headers)
        if self._client is not None:
            return await _fetch_json_with_single_retry(
                self._client, url, params=params, headers=merged, timeout=self.timeout
            )
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            return await _fetch_json_with_single_retry(
                client, url, params=params, headers=merged, timeout=self.timeout
            )


class SnapshotOpenMeteoAirQuality(OpenMeteoAirQualityProvider):
    """OpenMeteoAirQualityProvider configured with bounded timeout and single retry."""

    def __init__(
        self,
        *,
        client: Optional[httpx.AsyncClient] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ):
        super().__init__(timeout=timeout)
        self._client = client

    async def get_json(
        self, url: str, *, params: Optional[dict] = None, headers: Optional[dict] = None
    ) -> dict[str, Any]:
        merged = self._merge_headers(headers)
        if self._client is not None:
            return await _fetch_json_with_single_retry(
                self._client, url, params=params, headers=merged, timeout=self.timeout
            )
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            return await _fetch_json_with_single_retry(
                client, url, params=params, headers=merged, timeout=self.timeout
            )


def load_delhi_locations(path: str | Path = DEFAULT_LOCATIONS_FILE) -> list[dict[str, Any]]:
    """Load the configured Delhi locations JSON list."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list in {path}")
    return data


def _resolve_observation_timestamp(
    payload: dict[str, Any], fallback_ts: datetime
) -> datetime:
    """Resolve observation_ts from Open-Meteo payload or fall back to collected_at."""
    current = payload.get("current") if isinstance(payload, dict) else None
    raw_ts = current.get("time") if isinstance(current, dict) else None
    if raw_ts:
        iso = normalize_timestamp(raw_ts)
        if iso:
            return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return fallback_ts


def build_snapshot_rows(
    *,
    location_entry: dict[str, Any],
    h3_cell: str,
    collected_at: datetime,
    weather_payload: Optional[dict[str, Any]],
    air_quality_payload: Optional[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize weather + AQ Open-Meteo payloads and emit NULL rows for missing fields."""
    name = str(location_entry["name"])
    lat = float(location_entry["latitude"])
    lon = float(location_entry["longitude"])
    rows: list[dict[str, Any]] = []

    if weather_payload is not None:
        normalized_weather = records_from_open_meteo_current_payload(
            weather_payload,
            provider_name=OpenMeteoProvider.spec.name,
            latitude=lat,
            longitude=lon,
            source_url=OpenMeteoProvider.spec.api_url,
        )
        by_param = {rec["parameter_name"]: rec for rec in normalized_weather}
        obs_ts = _resolve_observation_timestamp(weather_payload, collected_at)

        for raw_key, mapping in OME_OPEN_PARAMETERS.items():
            if mapping is None:
                continue
            canonical, unit = mapping
            rec = by_param.get(canonical)
            if rec is not None:
                rows.append(
                    {
                        "location_name": name,
                        "latitude": lat,
                        "longitude": lon,
                        "h3_cell": h3_cell,
                        "provider": rec["provider"],
                        "collected_at": collected_at,
                        "observation_ts": datetime.fromisoformat(
                            str(rec["observation_ts"]).replace("Z", "+00:00")
                        ),
                        "parameter_name": canonical,
                        "measured_value": rec["measured_value"],
                        "unit": rec["unit"],
                        "original_unit": rec.get("original_unit"),
                        "measurement_type": rec.get("measurement_type", "MODELLED"),
                        "source_url": OpenMeteoProvider.spec.api_url,
                        "source_name": "Open-Meteo Weather (NWP model)",
                    }
                )
            else:
                # Preserve missing Open-Meteo fields explicitly as NULL (never 0)
                rows.append(
                    {
                        "location_name": name,
                        "latitude": lat,
                        "longitude": lon,
                        "h3_cell": h3_cell,
                        "provider": OpenMeteoProvider.spec.name,
                        "collected_at": collected_at,
                        "observation_ts": obs_ts,
                        "parameter_name": canonical,
                        "measured_value": None,
                        "unit": unit,
                        "original_unit": None,
                        "measurement_type": "MODELLED",
                        "source_url": OpenMeteoProvider.spec.api_url,
                        "source_name": "Open-Meteo Weather (NWP model)",
                    }
                )

    if air_quality_payload is not None:
        normalized_aq = records_from_open_meteo_air_quality_payload(
            air_quality_payload,
            provider_name=OpenMeteoAirQualityProvider.spec.name,
            latitude=lat,
            longitude=lon,
            source_url=OpenMeteoAirQualityProvider.spec.api_url,
        )
        by_param = {rec["parameter_name"]: rec for rec in normalized_aq}
        obs_ts = _resolve_observation_timestamp(air_quality_payload, collected_at)

        for raw_key, (canonical, unit) in OME_AIR_QUALITY_PARAMETERS.items():
            rec = by_param.get(canonical)
            if rec is not None:
                rows.append(
                    {
                        "location_name": name,
                        "latitude": lat,
                        "longitude": lon,
                        "h3_cell": h3_cell,
                        "provider": rec["provider"],
                        "collected_at": collected_at,
                        "observation_ts": datetime.fromisoformat(
                            str(rec["observation_ts"]).replace("Z", "+00:00")
                        ),
                        "parameter_name": canonical,
                        "measured_value": rec["measured_value"],
                        "unit": rec["unit"],
                        "original_unit": rec.get("original_unit"),
                        "measurement_type": rec.get("measurement_type", "MODELLED"),
                        "source_url": OpenMeteoAirQualityProvider.spec.api_url,
                        "source_name": "Open-Meteo Air Quality (CAMS model-based, not official sensor)",
                    }
                )
            else:
                # Preserve missing Open-Meteo AQ fields explicitly as NULL (never 0)
                rows.append(
                    {
                        "location_name": name,
                        "latitude": lat,
                        "longitude": lon,
                        "h3_cell": h3_cell,
                        "provider": OpenMeteoAirQualityProvider.spec.name,
                        "collected_at": collected_at,
                        "observation_ts": obs_ts,
                        "parameter_name": canonical,
                        "measured_value": None,
                        "unit": unit,
                        "original_unit": None,
                        "measurement_type": "MODELLED",
                        "source_url": OpenMeteoAirQualityProvider.spec.api_url,
                        "source_name": "Open-Meteo Air Quality (CAMS model-based, not official sensor)",
                    }
                )

    return rows


def _get_or_create_data_source(
    session: Session, provider_name: str, api_source_url: str
) -> DataSource:
    ds = session.query(DataSource).filter_by(provider=provider_name).first()
    if ds is None:
        ds = session.query(DataSource).filter_by(name=provider_name).first()
    if ds is None:
        ds = DataSource(
            name=provider_name,
            provider=provider_name,
            source_type="ingested",
            api_source_url=api_source_url,
            is_active=True,
        )
        session.add(ds)
        session.flush()
    return ds


def _get_or_create_location(session: Session, location_entry: dict[str, Any]) -> Location:
    lat = float(location_entry["latitude"])
    lon = float(location_entry["longitude"])
    name = str(location_entry["name"])
    district = str(location_entry.get("district") or "Delhi NCR")

    loc = (
        session.query(Location)
        .filter_by(name=name, location_type="delhi_snapshot")
        .first()
    )
    if loc is None:
        loc = (
            session.query(Location)
            .filter_by(latitude=lat, longitude=lon)
            .first()
        )
        if loc is not None and loc.name.startswith("Point ("):
            loc.name = name
            loc.location_type = "delhi_snapshot"
            loc.city = "Delhi"
            loc.region = district
            session.flush()
        elif loc is not None and loc.name != name:
            loc = None
    if loc is None:
        loc = Location(
            name=name,
            latitude=lat,
            longitude=lon,
            location_type="delhi_snapshot",
            city="Delhi",
            region=district,
            geom=f"SRID=4326;POINT({lon} {lat})",
        )
        session.add(loc)
        session.flush()
    return loc


def persist_snapshot_rows(
    session: Session,
    location_entry: dict[str, Any],
    rows: list[dict[str, Any]],
) -> int:
    """Persist snapshot rows idempotently using (location_id, parameter_name, collected_at)."""
    if not rows:
        return 0

    loc = _get_or_create_location(session, location_entry)
    ds_cache: dict[str, DataSource] = {}
    inserted = 0

    for row in rows:
        provider_name = row["provider"]
        if provider_name not in ds_cache:
            ds_cache[provider_name] = _get_or_create_data_source(
                session, provider_name, row["source_url"]
            )
        ds = ds_cache[provider_name]

        existing = (
            session.query(EnvironmentalObservation)
            .filter_by(
                location_id=loc.id,
                parameter_name=row["parameter_name"],
                collected_at=row["collected_at"],
            )
            .first()
        )
        if existing is not None:
            continue

        obs = EnvironmentalObservation(
            data_source_id=ds.id,
            location_id=loc.id,
            parameter_name=row["parameter_name"],
            measured_value=row["measured_value"],
            unit=row["unit"],
            original_unit=row.get("original_unit"),
            observation_ts=row["observation_ts"],
            collected_at=row["collected_at"],
            h3_cell=row["h3_cell"],
            measurement_type=row["measurement_type"],
            additional_metadata={
                "snapshot": True,
                "location_name": row["location_name"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "h3_cell": row["h3_cell"],
                "provider": row["provider"],
                "collected_at": row["collected_at"].isoformat(),
                "measurement_type": row["measurement_type"],
                "data_type": "modelled",
                "source_name": row["source_name"],
                "source_url": row["source_url"],
            },
        )
        try:
            with session.begin_nested():
                session.add(obs)
                session.flush()
            inserted += 1
        except IntegrityError:
            logger.info(
                "Duplicate skipped for %s (%s @ %s)",
                row["location_name"],
                row["parameter_name"],
                row["collected_at"].isoformat(),
            )

    return inserted


async def collect_delhi_snapshots(
    *,
    dry_run: bool = False,
    locations_file: str | Path = DEFAULT_LOCATIONS_FILE,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    session_factory: Callable[[], Session] = SessionLocal,
    collected_at: Optional[datetime] = None,
    weather_provider_cls: type[OpenMeteoProvider] = SnapshotOpenMeteoWeather,
    aq_provider_cls: type[OpenMeteoAirQualityProvider] = SnapshotOpenMeteoAirQuality,
) -> dict[str, Any]:
    """Collect real Open-Meteo readings for Delhi locations and optionally store in Postgres."""
    locations = load_delhi_locations(locations_file)
    run_collected_at = (collected_at or datetime.now(timezone.utc)).astimezone(timezone.utc)

    locations_attempted = len(locations)
    locations_stored = 0
    rows_stored = 0
    rows_prepared = 0
    failures: list[dict[str, str]] = []
    preview_rows: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=timeout) as client:
        if issubclass(weather_provider_cls, SnapshotOpenMeteoWeather):
            weather_provider = weather_provider_cls(client=client, timeout=timeout)
        else:
            weather_provider = weather_provider_cls(timeout=timeout)

        if issubclass(aq_provider_cls, SnapshotOpenMeteoAirQuality):
            aq_provider = aq_provider_cls(client=client, timeout=timeout)
        else:
            aq_provider = aq_provider_cls(timeout=timeout)

        session: Optional[Session] = None if dry_run else session_factory()
        try:
            for loc_entry in locations:
                name = str(loc_entry["name"])
                lat = float(loc_entry["latitude"])
                lon = float(loc_entry["longitude"])
                h3_cell = latlng_to_cell(lat, lon, DEFAULT_RESOLUTION)

                weather_payload: Optional[dict[str, Any]] = None
                aq_payload: Optional[dict[str, Any]] = None

                try:
                    w_res = await weather_provider.fetch(lat, lon)
                    weather_payload = w_res.payload
                except Exception as exc:  # noqa: BLE001
                    err_msg = str(exc)
                    logger.error(
                        "Weather fetch failed for %s (%s, %s): %s",
                        name,
                        lat,
                        lon,
                        err_msg,
                    )
                    failures.append(
                        {"location": name, "provider": "open-meteo", "error": err_msg}
                    )

                try:
                    aq_res = await aq_provider.fetch(lat, lon)
                    aq_payload = aq_res.payload
                except Exception as exc:  # noqa: BLE001
                    err_msg = str(exc)
                    logger.error(
                        "Air quality fetch failed for %s (%s, %s): %s",
                        name,
                        lat,
                        lon,
                        err_msg,
                    )
                    failures.append(
                        {
                            "location": name,
                            "provider": "open-meteo-air-quality",
                            "error": err_msg,
                        }
                    )

                if weather_payload is None and aq_payload is None:
                    logger.warning("Skipping %s: both weather and air-quality calls failed", name)
                    continue

                loc_rows = build_snapshot_rows(
                    location_entry=loc_entry,
                    h3_cell=h3_cell,
                    collected_at=run_collected_at,
                    weather_payload=weather_payload,
                    air_quality_payload=aq_payload,
                )
                rows_prepared += len(loc_rows)

                if dry_run:
                    preview_rows.extend(loc_rows)
                    if loc_rows:
                        locations_stored += 1
                    print(f"\n[DRY-RUN] {name} ({lat}, {lon}) | H3: {h3_cell} | collected_at: {run_collected_at.isoformat()}")
                    for r in loc_rows:
                        val_str = "null" if r["measured_value"] is None else f"{r['measured_value']} {r['unit']}"
                        print(f"  - {r['parameter_name']}: {val_str} [{r['provider']}, {r['measurement_type']}]")
                else:
                    assert session is not None
                    inserted = persist_snapshot_rows(session, loc_entry, loc_rows)
                    session.commit()
                    rows_stored += inserted
                    if inserted > 0:
                        locations_stored += 1
        except Exception:
            if session is not None:
                session.rollback()
            raise
        finally:
            if session is not None:
                session.close()

    return {
        "dry_run": dry_run,
        "collected_at": run_collected_at.isoformat(),
        "locations_attempted": locations_attempted,
        "locations_stored": locations_stored,
        "rows_stored": rows_stored,
        "rows_prepared": rows_prepared,
        "failures": failures,
        "preview_rows": preview_rows if dry_run else [],
    }


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect current Open-Meteo weather and air-quality readings for Delhi locations."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and print normalized values without writing to PostgreSQL.",
    )
    parser.add_argument(
        "--locations-file",
        default=DEFAULT_LOCATIONS_FILE,
        help="Path to Delhi locations JSON file.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="HTTP request timeout in seconds per provider call.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    args = _parse_args(argv)
    summary = asyncio.run(
        collect_delhi_snapshots(
            dry_run=args.dry_run,
            locations_file=args.locations_file,
            timeout=args.timeout,
        )
    )

    print("\n=== Delhi Snapshot Collection Summary ===")
    print(f"Mode: {'DRY-RUN (no DB writes)' if summary['dry_run'] else 'LIVE DB WRITE'}")
    print(f"Collected at (UTC): {summary['collected_at']}")
    print(f"Locations attempted: {summary['locations_attempted']}")
    if summary["dry_run"]:
        print(f"Locations with fetched data: {summary['locations_stored']}")
        print(f"Rows prepared (not written): {summary['rows_prepared']}")
        print(f"Rows stored: {summary['rows_stored']}")
    else:
        print(f"Locations stored: {summary['locations_stored']}")
        print(f"Rows stored: {summary['rows_stored']}")
    print(f"Failures: {len(summary['failures'])}")
    for fail in summary["failures"]:
        print(f"  - {fail['location']} ({fail['provider']}): {fail['error']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
