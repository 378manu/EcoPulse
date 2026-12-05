"""Validation for ingested observations and provider metadata.

Pure functions (no DB dependency) so they can be unit tested offline.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass
class ObservationRecord:
    """A single standardized observation ready for persistence."""

    parameter_name: str
    measured_value: float
    unit: str
    original_unit: Optional[str]
    observation_ts: str  # ISO-8601 UTC
    latitude: float
    longitude: float
    data_type: str
    provider: str
    station: Optional[str] = None
    source_metadata: Optional[dict[str, Any]] = None
    source_url: str = ""


@dataclass
class ValidationResult:
    """Outcome of validating an observation record."""

    ok: bool
    errors: list[str] = None  # type: ignore[assignment]
    record: Optional[ObservationRecord] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []


def validate_latitude(latitude: Optional[float]) -> Optional[float]:
    """Return latitude if valid else None."""
    if latitude is None:
        return None
    try:
        val = float(latitude)
    except (TypeError, ValueError):
        return None
    if -90.0 <= val <= 90.0:
        return val
    return None


def validate_longitude(longitude: Optional[float]) -> Optional[float]:
    """Return longitude if valid else None."""
    if longitude is None:
        return None
    try:
        val = float(longitude)
    except (TypeError, ValueError):
        return None
    if -180.0 <= val <= 180.0:
        return val
    return None


def validate_coordinates(latitude: Optional[float], longitude: Optional[float]) -> tuple[bool, list[str]]:
    """Validate coordinate pair. Returns (ok, errors)."""
    errors: list[str] = []
    lat = validate_latitude(latitude)
    lon = validate_longitude(longitude)
    if lat is None:
        errors.append("Invalid latitude")
    if lon is None:
        errors.append("Invalid longitude")
    if lat is None or lon is None:
        errors.append("Coordinates required")
    return (len(errors) == 0, errors)


def validate_parameter_name(parameter_name: str) -> Optional[str]:
    """Return parameter name if non-empty else None."""
    name = parameter_name.strip() if isinstance(parameter_name, str) else ""
    return name or None


def validate_observation_value(value: Any) -> tuple[bool, Optional[float], list[str]]:
    """Validate a measured value. Returns (ok, value, errors)."""
    errors: list[str] = []
    if value is None:
        errors.append("Missing measured value")
        return False, None, errors
    try:
        num = float(value)
    except (TypeError, ValueError):
        errors.append(f"Non-numeric value: {value!r}")
        return False, None, errors
    if num != num:  # NaN check
        errors.append("NaN value")
        return False, None, errors
    if num in (float("inf"), float("-inf")):
        errors.append("Infinite value")
        return False, None, errors
    return True, num, errors


def normalize_timestamp(ts: Any) -> Optional[str]:
    """Return ISO-8601 UTC timestamp string if valid."""
    if ts is None:
        return None
    if isinstance(ts, str):
        # Basic validation: try parsing then re-serialize
        try:
            parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    if isinstance(ts, datetime):
        return ts.astimezone(timezone.utc).isoformat()
    return None


@dataclass
class GeoContextRecord:
    """Geographic context data point."""

    feature_type: str
    name: Optional[str]
    category: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    properties: dict[str, Any] = None  # type: ignore[assignment]

    def __post_init__(self):
        if self.properties is None:
            self.properties = {}


def validate_geo_context(record: GeoContextRecord) -> tuple[bool, list[str]]:
    """Basic validation for geo context records. Returns (ok, errors)."""
    errors: list[str] = []
    if not record.feature_type:
        errors.append("Missing feature_type")
    if record.latitude is not None and not validate_latitude(record.latitude):
        errors.append("Invalid geo context latitude")
    if record.longitude is not None and not validate_longitude(record.longitude):
        errors.append("Invalid geo context longitude")
    return (len(errors) == 0, errors)