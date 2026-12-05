"""Normalizers that convert raw provider payloads into standard observation dicts."""

from __future__ import annotations

from typing import Any, Optional

from .validator import validate_coordinates, normalize_timestamp


# Open-Meteo hourly parameter -> (canonical parameter name, standardized unit)
OME_OPEN_PARAMETERS: dict[str, Optional[tuple[str, str]]] = {
    "temperature_2m": ("temperature", "°C"),
    "relative_humidity_2m": ("relative_humidity", "%"),
    "apparent_temperature": ("apparent_temperature", "°C"),
    "wind_speed_10m": ("wind_speed", "km/h"),
    "wind_direction_10m": ("wind_direction", "degrees"),
    "precipitation": ("precipitation", "mm"),
    "rain": ("rainfall", "mm"),
    "surface_pressure": ("surface_pressure", "hPa"),
    "uv_index": ("uv_index", "dimensionless"),
    "weathercode": None,  # weather code — not a measured value
}

# OpenAQ parameter -> (canonical parameter name, standardized unit)
OPENAQ_PARAMETERS: dict[str, Optional[tuple[str, str]]] = {
    "pm25": ("pm2.5", "µg/m³"),
    "pm10": ("pm10", "µg/m³"),
    "no2": ("no2", "µg/m³"),
    "so2": ("so2", "µg/m³"),
    "co": ("co", "µg/m³"),
    "o3": ("o3", "µg/m³"),
}


def _normalize_one(
    parameter: str,
    value: Any,
    unit: str,
    observation_ts: Any,
    data_type: str,
    provider: str,
    original_unit: Optional[str] = None,
    station: Optional[str] = None,
    source_metadata: Optional[dict[str, Any]] = None,
    source_url: str = "",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict[str, Any]:
    """Normalize one raw measurement into a dict suitable for persistence.

    Returns dict: {ok, errors, record_dict or None}.
    Missing values are skipped (never converted to zero).
    """
    errors: list[str] = []

    # Parameter name
    if not isinstance(parameter, str) or not parameter.strip():
        return {"ok": False, "errors": ["Invalid parameter name"], "record_dict": None}
    param = parameter.strip()

    # Value
    if value is None:
        return {"ok": False, "errors": ["Missing measured value"], "record_dict": None}
    try:
        num = float(value)
    except (TypeError, ValueError):
        return {"ok": False, "errors": [f"Non-numeric value: {value!r}"], "record_dict": None}
    if num != num:
        return {"ok": False, "errors": ["NaN value"], "record_dict": None}
    if num in (float("inf"), float("-inf")):
        return {"ok": False, "errors": ["Infinite value"], "record_dict": None}

    # Timestamp
    ts = normalize_timestamp(observation_ts)
    if ts is None:
        return {"ok": False, "errors": ["Invalid observation timestamp"], "record_dict": None}

    # Coordinates
    ok, coord_errors = validate_coordinates(latitude, longitude)
    if not ok:
        return {"ok": False, "errors": coord_errors, "record_dict": None}

    return {
        "ok": True,
        "errors": errors,
        "record_dict": {
            "parameter_name": param,
            "measured_value": num,
            "unit": unit,
            "original_unit": original_unit,
            "observation_ts": ts,
            "data_type": data_type,
            "provider": provider,
            "station": station,
            "source_metadata": source_metadata,
            "source_url": source_url,
            "latitude": float(latitude) if latitude is not None else 0.0,
            "longitude": float(longitude) if longitude is not None else 0.0,
        },
    }


def records_from_open_meteo_payload(
    payload: dict[str, Any],
    provider_name: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> list[dict[str, Any]]:
    """Extract ObservationRecord dicts from a raw Open-Meteo JSON *payload* dict.

    Returns only successfully normalized records. Missing values are skipped
    (never converted to zero).
    """
    records: list[dict[str, Any]] = []
    hourly = payload.get("hourly") if isinstance(payload, dict) else None
    if not hourly or not isinstance(hourly, dict):
        return records
    time_col = hourly.get("time") or []
    for i, ts in enumerate(time_col):
        for param_key, mapping in OME_OPEN_PARAMETERS.items():
            if mapping is None:
                continue
            canonical, unit = mapping
            value = hourly.get(param_key)
            if value is None or (isinstance(value, list) and i >= len(value)):
                continue
            ts_iso = normalize_timestamp(ts)
            if ts_iso is None:
                continue
            norm = _normalize_one(
                parameter=canonical,
                value=value[i] if isinstance(value, list) else value,
                unit=unit,
                observation_ts=ts_iso,
                data_type="observed",
                provider=provider_name,
                latitude=latitude,
                longitude=longitude,
            )
            if norm["ok"] and norm["record_dict"]:
                records.append(norm["record_dict"])
    return records


def records_from_openaq_payload(
    payload: dict[str, Any],
    provider_name: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> list[dict[str, Any]]:
    """Extract ObservationRecord dicts from a raw OpenAQ JSON *payload* dict."""
    records: list[dict[str, Any]] = []
    observations = payload.get("results") if isinstance(payload, dict) else None
    if not observations:
        return records
    for item in observations:
        param = item.get("parameter")
        mapping = OPENAQ_PARAMETERS.get(param)
        if mapping is None:
            continue
        canonical, unit = mapping
        value = item.get("value")
        ts = item.get("datetime")
        ts_iso = normalize_timestamp(ts) if ts else None
        if ts_iso is None:
            continue
        norm = _normalize_one(
            parameter=canonical,
            value=value,
            unit=unit,
            observation_ts=ts_iso,
            data_type="observed",
            provider=provider_name,
            original_unit=item.get("unit"),
            station=item.get("station"),
            latitude=latitude,
            longitude=longitude,
        )
        if norm["ok"] and norm["record_dict"]:
            records.append(norm["record_dict"])
    return records