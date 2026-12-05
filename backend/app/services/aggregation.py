"""Environmental observation aggregation by H3 cell.

Groups observations into H3 hexagonal cells for spatial risk mapping.

Each cell aggregates observations by parameter within a time window:
- mean, median, min, max, count
- data freshness (oldest/newest observation)
- data provenance (data sources, quality)
- observation count (for coverage assessment)

Important: Cells without observations are NOT returned — missing data is
never filled with zero. The caller (risk calculation) checks observation
counts and treats low counts as insufficient data.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.models import EnvironmentalObservation, Location
from .geospatial.h3_service import DEFAULT_RESOLUTION, latlng_to_cell
from .ingestion.normalizer import to_measurement_type


class CellAggregation:
    """Aggregated observations for a single H3 cell and parameter."""

    def __init__(
        self,
        h3_cell: str,
        parameter_name: str,
        resolution: int,
        centre_lat: float,
        centre_lng: float,
        mean: float,
        median: float,
        minimum: float,
        maximum: float,
        count: int,
        oldest_ts: datetime,
        newest_ts: datetime,
        data_sources: List[str],
        quality_statuses: List[str],
        units: List[str],
        source_provider_map: Optional[Dict[str, Optional[str]]] = None,
        measurement_types: Optional[List[str]] = None,
    ):
        self.h3_cell = h3_cell
        self.parameter_name = parameter_name
        self.resolution = resolution
        self.centre_lat = centre_lat
        self.centre_lng = centre_lng
        self.mean = mean
        self.median = median
        self.minimum = minimum
        self.maximum = maximum
        self.count = count
        self.oldest_ts = oldest_ts
        self.newest_ts = newest_ts
        self.data_sources = data_sources
        self.quality_statuses = quality_statuses
        self.units = units
        self.source_provider_map: Dict[str, Optional[str]] = (
            source_provider_map if source_provider_map is not None else {}
        )
        self.measurement_types: List[str] = (
            measurement_types if measurement_types is not None else []
        )

    @property
    def age_seconds(self) -> float:
        """Age of the newest observation in seconds."""
        return (datetime.utcnow() - self.newest_ts.replace(tzinfo=None)).total_seconds()

    @property
    def freshness_hours(self) -> float:
        """Age of the newest observation in hours."""
        return self.age_seconds / 3600.0

    @property
    def has_valid_data(self) -> bool:
        """True if count > 0 and at least one validated or raw quality."""
        return self.count > 0 and len(self.quality_statuses) > 0

    def to_dict(self) -> dict:
        return {
            "h3_cell": self.h3_cell,
            "parameter_name": self.parameter_name,
            "resolution": self.resolution,
            "centre_lat": self.centre_lat,
            "centre_lng": self.centre_lng,
            "mean": self.mean,
            "median": self.median,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "count": self.count,
            "oldest_ts": self.oldest_ts.isoformat(),
            "newest_ts": self.newest_ts.isoformat(),
            "data_sources": self.data_sources,
            "quality_statuses": self.quality_statuses,
            "units": self.units,
            "source_provider_map": self.source_provider_map,
            "measurement_types": self.measurement_types,
            "age_seconds": self.age_seconds,
            "freshness_hours": self.freshness_hours,
            "has_valid_data": self.has_valid_data,
        }


def aggregate_observations(
    session: Session,
    resolution: int = DEFAULT_RESOLUTION,
    hours_back: Optional[int] = 24,
    location_ids: Optional[List[UUID]] = None,
    center_lat: Optional[float] = None,
    center_lng: Optional[float] = None,
    radius_km: Optional[float] = None,
    snapshot_only: bool = False,
) -> Dict[str, Dict[str, CellAggregation]]:
    """Aggregate environmental observations into H3 cells.

    Args:
        session: SQLAlchemy session.
        resolution: H3 resolution (default 7).
        hours_back: Time window in hours (None = all time).
        location_ids: Optional list of location UUIDs to filter.
        center_lat: Optional center latitude for PostGIS spatial filter.
        center_lng: Optional center longitude for PostGIS spatial filter.
        radius_km: Optional radius in km for PostGIS ST_DWithin (uses GiST index).

    Returns:
        Dict mapping h3_cell -> Dict[parameter_name -> CellAggregation].
        Only cells with at least one observation are included.
    """
    # Build base query joining observations with locations.
    if snapshot_only:
        stmt = (
            select(
                EnvironmentalObservation.parameter_name,
                EnvironmentalObservation.measured_value,
                EnvironmentalObservation.unit,
                EnvironmentalObservation.observation_ts,
                EnvironmentalObservation.quality_status,
                EnvironmentalObservation.data_source_id,
                EnvironmentalObservation.additional_metadata,
                Location.latitude,
                Location.longitude,
                EnvironmentalObservation.collected_at,
                EnvironmentalObservation.location_id,
            )
            .join(Location, EnvironmentalObservation.location_id == Location.id)
            .where(EnvironmentalObservation.collected_at.is_not(None))
        )
    else:
        stmt = (
            select(
                EnvironmentalObservation.parameter_name,
                EnvironmentalObservation.measured_value,
                EnvironmentalObservation.unit,
                EnvironmentalObservation.observation_ts,
                EnvironmentalObservation.quality_status,
                EnvironmentalObservation.data_source_id,
                EnvironmentalObservation.additional_metadata,
                Location.latitude,
                Location.longitude,
            )
            .join(Location, EnvironmentalObservation.location_id == Location.id)
        )

    if location_ids:
        stmt = stmt.where(EnvironmentalObservation.location_id.in_(location_ids))

    if center_lat is not None and center_lng is not None and radius_km is not None:
        point_geog = func.ST_SetSRID(func.ST_MakePoint(center_lng, center_lat), 4326)
        stmt = stmt.where(
            or_(
                Location.geom.is_(None),
                func.ST_DWithin(Location.geom, point_geog, float(radius_km) * 1000.0),
            )
        )

    if not snapshot_only and hours_back is not None:
        cutoff = datetime.utcnow() - timedelta(hours=hours_back)
        stmt = stmt.where(EnvironmentalObservation.observation_ts >= cutoff)

    rows = session.execute(stmt).fetchall()

    if snapshot_only and rows:
        latest_per_loc: Dict[Any, Any] = {}
        for row in rows:
            loc_id = row[10]
            c_at = row[9]
            if c_at is None:
                continue
            prev = latest_per_loc.get(loc_id)
            if prev is None or c_at > prev:
                latest_per_loc[loc_id] = c_at
        rows = [row[:9] for row in rows if row[10] in latest_per_loc and row[9] == latest_per_loc[row[10]]]

    # Group by (h3_cell, parameter_name) -> list of observation dicts
    groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}

    for row in rows:
        if len(row) == 9:
            param, val, unit, ts, quality, source_id, meta, lat, lon = row
        else:
            param, val, unit, ts, quality, source_id, lat, lon = row
            meta = None

        if lat is None or lon is None or val is None:
            continue
        try:
            numeric_val = float(val)
        except (TypeError, ValueError):
            continue
        try:
            h3_cell = latlng_to_cell(float(lat), float(lon), resolution)
        except (ValueError, TypeError):
            continue

        meta_dict = meta if isinstance(meta, dict) else {}
        m_type = meta_dict.get("measurement_type") or to_measurement_type(
            meta_dict.get("data_type")
        )

        key = (h3_cell, param)
        if key not in groups:
            groups[key] = []
        groups[key].append(
            {
                "value": numeric_val,
                "unit": unit or "unknown",
                "ts": ts,
                "quality": quality,
                "source_id": source_id,
                "measurement_type": m_type,
                "lat": float(lat),
                "lng": float(lon),
            }
        )

    # Compute aggregations per cell+parameter.
    result: Dict[str, Dict[str, CellAggregation]] = {}

    for (h3_cell, param), obs_list in groups.items():
        if not obs_list:
            continue

        # Use h3 cell centre as the representative coordinates.
        # Import cell_to_latlng lazily to avoid circular imports.
        from .geospatial.h3_service import cell_to_latlng

        centre_lat, centre_lng = cell_to_latlng(h3_cell)

        values = [o["value"] for o in obs_list]
        timestamps = [o["ts"] for o in obs_list if o["ts"] is not None]

        # Compute statistics.
        mean_val = sum(values) / len(values) if values else 0.0
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        if n % 2 == 1:
            median_val = sorted_vals[n // 2]
        else:
            median_val = (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2.0
        min_val = min(values) if values else 0.0
        max_val = max(values) if values else 0.0

        # Data sources and quality statuses (unique).
        sources = sorted(set(str(o["source_id"]) for o in obs_list if o["source_id"]))
        qualities = sorted(set(str(o["quality"]) for o in obs_list if o["quality"]))
        units = sorted(set(o["unit"] for o in obs_list if o["unit"]))
        measurement_types = sorted(
            set(str(o["measurement_type"]) for o in obs_list if o.get("measurement_type"))
        )

        # Batch-resolve DataSource provider for all source IDs (single query per cell+param).
        source_provider_map: Dict[str, Optional[str]] = {}
        if sources:
            # Parse source IDs as UUIDs and look up DataSource.provider
            valid_uuids: List[UUID] = []
            for s in sources:
                try:
                    valid_uuids.append(UUID(s))
                except (ValueError, TypeError):
                    pass
            if valid_uuids:
                from backend.app.models.data_source import DataSource as DS
                stmt = select(DS.id, DS.provider).where(DS.id.in_(valid_uuids))
                provider_rows = session.execute(stmt).fetchall()
                for ds_id, provider in provider_rows:
                    source_provider_map[str(ds_id)] = provider
            # Mark any source IDs not found in DataSource as None
            for s in sources:
                if s not in source_provider_map:
                    source_provider_map[s] = None

        oldest_ts = min(timestamps) if timestamps else datetime.utcnow()
        newest_ts = max(timestamps) if timestamps else datetime.utcnow()

        agg = CellAggregation(
            h3_cell=h3_cell,
            parameter_name=param,
            resolution=resolution,
            centre_lat=centre_lat,
            centre_lng=centre_lng,
            mean=mean_val,
            median=median_val,
            minimum=min_val,
            maximum=max_val,
            count=len(obs_list),
            oldest_ts=oldest_ts,
            newest_ts=newest_ts,
            data_sources=sources,
            quality_statuses=qualities,
            units=units,
            source_provider_map=source_provider_map,
            measurement_types=measurement_types,
        )

        if h3_cell not in result:
            result[h3_cell] = {}
        result[h3_cell][param] = agg

    return result


__all__ = [
    "CellAggregation",
    "aggregate_observations",
]