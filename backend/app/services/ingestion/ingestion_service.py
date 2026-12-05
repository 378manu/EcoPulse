"""Ingestion service.

Orchestrates retrieval (provider connectors), normalization, validation
and persistence into EnvironmentalObservation.

Constructor takes a SQLAlchemy session factory so the caller (routes or tests)
can inject whatever session management they prefer.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, List, Callable, Optional

from sqlalchemy.orm import Session

from .base import DataType, IngestionError
from .normalizer import (
    records_from_open_meteo_air_quality_payload,
    records_from_open_meteo_current_payload,
    records_from_open_meteo_payload,
    records_from_openaq_payload,
    to_measurement_type,
)
from .open_meteo import OpenMeteoAirQualityProvider, OpenMeteoProvider
from .openaq import OpenAQProvider
from .osm import OverpassProvider
from ...models import DataSource, EnvironmentalObservation, Location

logger = logging.getLogger(__name__)


class DuplicateGuard:
    """Track observations added in the current session to prevent
    duplicate persistence."""

    def __init__(self):
        self._added: set[tuple[str, str, float, float, str]] = set()

    def is_duplicate(self, parameter_name: str, observation_ts: str, lat: float, lon: float, provider: str) -> bool:
        key = (parameter_name, observation_ts, lat, lon, provider)
        return key in self._added

    def mark(self, parameter_name: str, observation_ts: str, lat: float, lon: float, provider: str):
        self._added.add((parameter_name, observation_ts, lat, lon, provider))

    def reset(self):
        self._added.clear()


class IngestionService:
    """Orchestrate retrieval, normalization, validation and persistence."""

    def __init__(self, session_factory: Optional[Callable[[], Session]] = None):
        self.session_factory = session_factory
        self.dup_guard = DuplicateGuard()

    async def _persist(self, records: List[dict[str, Any]]) -> int:
        """Persist normalized observation dicts into EnvironmentalObservation.

        Each provider identity gets its own DataSource record; existing
        DataSource rows are reused (no duplicates). Records whose provider is
        missing or unknown fall back to an "internal" DataSource.
        """
        if self.session_factory is None:
            logger.warning("No session factory configured; skipping persistence")
            return 0
        session = self.session_factory()
        try:
            persisted = 0
            ds_cache: dict[str, Any] = {}

            def resolve_data_source(provider_name: str) -> Any:
                if provider_name in ds_cache:
                    return ds_cache[provider_name]
                ds = session.query(DataSource).filter_by(provider=provider_name).first()
                if ds is None:
                    ds = DataSource(
                        name=provider_name,
                        provider=provider_name,
                        source_type="ingested",
                        is_active=True,
                    )
                    session.add(ds)
                    session.flush()
                ds_cache[provider_name] = ds
                return ds

            for rec in records:
                provider_name = rec.get("provider") or "internal"
                ds = resolve_data_source(provider_name)

                if self.dup_guard.is_duplicate(
                    rec.get("parameter_name", ""),
                    rec.get("observation_ts", ""),
                    float(rec.get("latitude", 0) or 0),
                    float(rec.get("longitude", 0) or 0),
                    rec.get("provider", ""),
                ):
                    continue
                # Resolve observation_ts (required, non-null).
                obs_ts = None
                if rec.get("observation_ts"):
                    try:
                        parsed = datetime.fromisoformat(rec["observation_ts"])
                        if parsed.tzinfo is None:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        else:
                            parsed = parsed.astimezone(timezone.utc)
                        obs_ts = parsed
                    except (ValueError, TypeError):
                        obs_ts = None
                if obs_ts is None:
                    obs_ts = datetime.now(timezone.utc)
                # Resolve measured_value (never convert None to 0.0)
                raw_val = rec.get("measured_value")
                if raw_val is None:
                    continue
                measured_val = float(raw_val)

                # Resolve location from coordinates (required non-null FK).
                raw_lat = rec.get("latitude")
                raw_lon = rec.get("longitude")
                if raw_lat is None or raw_lon is None:
                    continue
                lat = float(raw_lat)
                lon = float(raw_lon)
                loc = session.query(Location).filter_by(latitude=lat, longitude=lon).first()
                if loc is None:
                    loc = Location(
                        name=f"Point ({lat},{lon})",
                        latitude=lat,
                        longitude=lon,
                        location_type="ingested",
                        geom=f"SRID=4326;POINT({lon} {lat})",
                    )
                    session.add(loc)
                    session.flush()
                elif getattr(loc, "geom", None) is None:
                    loc.geom = f"SRID=4326;POINT({lon} {lat})"

                # Avoid duplicate DB rows when using a real SQLAlchemy session
                if hasattr(session, "execute") and loc.id is not None and ds.id is not None:
                    from sqlalchemy import select as sa_select

                    existing_id = session.execute(
                        sa_select(EnvironmentalObservation.id).where(
                            EnvironmentalObservation.location_id == loc.id,
                            EnvironmentalObservation.data_source_id == ds.id,
                            EnvironmentalObservation.parameter_name == rec.get("parameter_name"),
                            EnvironmentalObservation.observation_ts == obs_ts,
                        ).limit(1)
                    ).scalar_one_or_none()
                    if existing_id is not None:
                        self.dup_guard.mark(
                            rec.get("parameter_name", ""),
                            rec.get("observation_ts", ""),
                            lat,
                            lon,
                            rec.get("provider", ""),
                        )
                        continue

                measurement_type = rec.get("measurement_type") or to_measurement_type(rec.get("data_type"))
                # Store lat/lon and provenance in additional_metadata
                additional_metadata = {
                    "provider": rec.get("provider"),
                    "data_type": rec.get("data_type"),
                    "measurement_type": measurement_type,
                    "source_metadata": rec.get("source_metadata"),
                    "source_url": rec.get("source_url"),
                    "station": rec.get("station"),
                    "latitude": lat,
                    "longitude": lon,
                }
                obs = EnvironmentalObservation(
                    parameter_name=rec.get("parameter_name"),
                    measured_value=measured_val,
                    unit=rec.get("unit") or "unknown",
                    original_unit=rec.get("original_unit"),
                    observation_ts=obs_ts,
                    quality_status="raw",
                    data_source_id=ds.id,
                    location_id=loc.id,
                    additional_metadata=additional_metadata,
                )
                session.merge(obs)
                persisted += 1
                self.dup_guard.mark(
                    rec.get("parameter_name", ""),
                    rec.get("observation_ts", ""),
                    lat,
                    lon,
                    rec.get("provider", ""),
                )
            session.commit()
            return persisted
        except Exception:
            session.rollback()
            logger.exception("Failed to persist observations")
            return 0
        finally:
            session.close()

    async def ingest_open_meteo(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch Open-Meteo data and persist new observations."""
        provider = OpenMeteoProvider()
        result = await provider.fetch(latitude, longitude)
        records = records_from_open_meteo_payload(
            payload=result.payload,
            provider_name=result.provider,
            latitude=latitude,
            longitude=longitude,
        )
        persisted = await self._persist(records)
        return {
            "provider": result.provider,
            "latitude": latitude,
            "longitude": longitude,
            "new_observations": persisted,
            "total_hourly_entries": len(result.payload.get("hourly", {}).get("time", [])) if result.payload else 0,
        }

    async def ingest_openaq(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch OpenAQ data and persist new observations."""
        provider = OpenAQProvider()
        result = await provider.fetch(latitude, longitude)
        records = records_from_openaq_payload(
            payload=result.payload,
            provider_name=result.provider,
            latitude=latitude,
            longitude=longitude,
        )
        persisted = await self._persist(records)
        return {
            "provider": result.provider,
            "latitude": latitude,
            "longitude": longitude,
            "new_observations": persisted,
            "total_measurements": len(result.payload.get("results", [])) if result.payload else 0,
        }

    async def ingest_geographic_context(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch Overpass geographic context and persist as observations."""
        provider = OverpassProvider()
        result = await provider.fetch(latitude, longitude)
        observations = result.payload.get("elements", []) if isinstance(result.payload, dict) else []
        records: list[dict[str, Any]] = []
        for el in observations:
            if isinstance(el, dict) and "lat" in el and "lon" in el:
                tags = el.get("tags", {})
                rec = {
                    "parameter_name": f"geo:{tags.get('name', 'unknown')}",
                    "measured_value": 0.0,
                    "unit": "dimensionless",
                    "original_unit": None,
                    "observation_ts": None,
                    "data_type": "geographic_context",
                    "provider": provider.spec.name,
                    "station": None,
                    "source_metadata": tags,
                    "source_url": provider.spec.api_url,
                    "latitude": el["lat"],
                    "longitude": el["lon"],
                }
                records.append(rec)
        persisted = await self._persist(records)
        return {
            "provider": provider.spec.name,
            "latitude": latitude,
            "longitude": longitude,
            "new_observations": persisted,
        }

    async def ingest_location_monitoring(
        self,
        latitude: float,
        longitude: float,
        weather_provider: Optional[OpenMeteoProvider] = None,
        air_quality_provider: Optional[OpenMeteoAirQualityProvider] = None,
    ) -> dict[str, Any]:
        """Fetch current weather + model-based air quality from Open-Meteo, normalize, and persist."""
        import asyncio

        w_provider = weather_provider or OpenMeteoProvider()
        aq_provider = air_quality_provider or OpenMeteoAirQualityProvider()

        weather_res, aq_res = await asyncio.gather(
            w_provider.fetch(latitude, longitude),
            aq_provider.fetch(latitude, longitude),
            return_exceptions=True,
        )

        weather_records: list[dict[str, Any]] = []
        aq_records: list[dict[str, Any]] = []
        errors: dict[str, str] = {}

        if isinstance(weather_res, Exception):
            logger.warning("Open-Meteo weather fetch failed: %s", weather_res)
            errors["weather"] = str(weather_res)
        else:
            weather_records = records_from_open_meteo_current_payload(
                payload=weather_res.payload,
                provider_name=weather_res.provider,
                latitude=latitude,
                longitude=longitude,
                source_url=w_provider.spec.api_url,
            )

        if isinstance(aq_res, Exception):
            logger.warning("Open-Meteo air quality fetch failed: %s", aq_res)
            errors["air_quality"] = str(aq_res)
        else:
            aq_records = records_from_open_meteo_air_quality_payload(
                payload=aq_res.payload,
                provider_name=aq_res.provider,
                latitude=latitude,
                longitude=longitude,
                source_url=aq_provider.spec.api_url,
            )

        all_records = weather_records + aq_records
        persisted = await self._persist(all_records) if all_records else 0

        return {
            "latitude": latitude,
            "longitude": longitude,
            "weather_records": weather_records,
            "air_quality_records": aq_records,
            "new_observations": persisted,
            "errors": errors,
        }