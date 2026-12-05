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


# Open-Meteo air-quality parameter -> (canonical parameter name, standardized unit)
OME_AIR_QUALITY_PARAMETERS: dict[str, tuple[str, str]] = {
    "pm2_5": ("pm2.5", "µg/m³"),
    "pm10": ("pm10", "µg/m³"),
    "nitrogen_dioxide": ("no2", "µg/m³"),
    "carbon_monoxide": ("co", "µg/m³"),
    "ozone": ("o3", "µg/m³"),
    "sulphur_dioxide": ("so2", "µg/m³"),
}

# Canonical DataType -> strict Data Integrity measurement_type
MEASUREMENT_TYPE_MAP: dict[str, str] = {
    "observed": "MEASURED",
    "measured": "MEASURED",
    "modelled": "MODELLED",
    "forecast": "FORECAST",
    "unknown": "UNKNOWN",
}


def to_measurement_type(data_type: Optional[str]) -> str:
    """Map internal data_type string to MEASURED | MODELLED | FORECAST | UNKNOWN."""
    if not data_type:
        return "UNKNOWN"
    return MEASUREMENT_TYPE_MAP.get(str(data_type).strip().lower(), "UNKNOWN")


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
    measurement_type: Optional[str] = None,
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

    m_type = measurement_type or to_measurement_type(data_type)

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
            "measurement_type": m_type,
            "provider": provider,
            "station": station,
            "source_metadata": source_metadata,
            "source_url": source_url,
            "latitude": float(latitude) if latitude is not None else 0.0,
            "longitude": float(longitude) if longitude is not None else 0.0,
        },
    }


def records_from_open_meteo_current_payload(
    payload: dict[str, Any],
    provider_name: str = "open-meteo",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    source_url: str = "https://api.open-meteo.com/v1/forecast",
) -> list[dict[str, Any]]:
    """Extract current weather ObservationRecord dicts from an Open-Meteo payload.

    Reads ``payload['current']`` (and falls back to matching hour in
    ``payload['hourly']`` for parameters like ``uv_index`` if omitted from
    ``current``). Missing values are skipped, never converted to zero.
    """
    records: list[dict[str, Any]] = []
    if not isinstance(payload, dict):
        return records

    current = payload.get("current")
    if not isinstance(current, dict) or not current.get("time"):
        # Fallback to current_weather if present
        cw = payload.get("current_weather")
        if not isinstance(cw, dict) or not cw.get("time"):
            return records
        current = {
            "time": cw.get("time"),
            "temperature_2m": cw.get("temperature"),
            "wind_speed_10m": cw.get("windspeed"),
            "wind_direction_10m": cw.get("winddirection"),
        }

    ts_iso = normalize_timestamp(current.get("time"))
    if ts_iso is None:
        return records

    current_units = payload.get("current_units") if isinstance(payload.get("current_units"), dict) else {}
    hourly = payload.get("hourly") if isinstance(payload.get("hourly"), dict) else {}
    hourly_times = hourly.get("time") if isinstance(hourly.get("time"), list) else []
    hourly_idx: Optional[int] = None
    if hourly_times:
        raw_time = str(current.get("time"))
        # Match exact hour prefix (e.g. "2026-12-05T06")
        hour_prefix = raw_time[:13]
        for idx, ht in enumerate(hourly_times):
            if str(ht).startswith(hour_prefix):
                hourly_idx = idx
                break

    seen_params: set[str] = set()
    for param_key, mapping in OME_OPEN_PARAMETERS.items():
        if mapping is None:
            continue
        canonical, unit = mapping
        val = current.get(param_key)
        orig_unit = current_units.get(param_key)
        obs_ts = ts_iso
        if val is None and hourly_idx is not None:
            h_vals = hourly.get(param_key)
            if isinstance(h_vals, list) and hourly_idx < len(h_vals):
                val = h_vals[hourly_idx]
                obs_ts = normalize_timestamp(hourly_times[hourly_idx]) or ts_iso
                hourly_units = payload.get("hourly_units") if isinstance(payload.get("hourly_units"), dict) else {}
                orig_unit = orig_unit or hourly_units.get(param_key)

        norm = _normalize_one(
            parameter=canonical,
            value=val,
            unit=unit,
            original_unit=orig_unit,
            observation_ts=obs_ts,
            data_type="modelled",
            measurement_type="MODELLED",
            provider=provider_name,
            source_metadata={"provider_type": "weather_model", "source_name": "Open-Meteo Weather (NWP model)"},
            source_url=source_url,
            latitude=latitude,
            longitude=longitude,
        )
        if norm["ok"] and norm["record_dict"] and canonical not in seen_params:
            seen_params.add(canonical)
            records.append(norm["record_dict"])

    return records


def records_from_open_meteo_air_quality_payload(
    payload: dict[str, Any],
    provider_name: str = "open-meteo-air-quality",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    source_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality",
) -> list[dict[str, Any]]:
    """Extract current air quality ObservationRecord dicts from Open-Meteo AQ payload.

    Always tagged as MODELLED (CAMS atmospheric composition model, not official
    ground sensor measurement). Missing values are skipped, never zeroed.
    """
    records: list[dict[str, Any]] = []
    if not isinstance(payload, dict):
        return records

    current = payload.get("current")
    current_units = payload.get("current_units") if isinstance(payload.get("current_units"), dict) else {}
    hourly = payload.get("hourly") if isinstance(payload.get("hourly"), dict) else {}
    hourly_times = hourly.get("time") if isinstance(hourly.get("time"), list) else []

    if isinstance(current, dict) and current.get("time"):
        ts_iso = normalize_timestamp(current.get("time"))
        if ts_iso is None:
            return records
        for param_key, (canonical, unit) in OME_AIR_QUALITY_PARAMETERS.items():
            val = current.get(param_key)
            norm = _normalize_one(
                parameter=canonical,
                value=val,
                unit=unit,
                original_unit=current_units.get(param_key),
                observation_ts=ts_iso,
                data_type="modelled",
                measurement_type="MODELLED",
                provider=provider_name,
                source_metadata={
                    "provider_type": "air_quality_model",
                    "source_name": "Open-Meteo Air Quality (CAMS model-based, not official sensor)",
                },
                source_url=source_url,
                latitude=latitude,
                longitude=longitude,
            )
            if norm["ok"] and norm["record_dict"]:
                records.append(norm["record_dict"])
        return records

    # Fallback: latest non-null entry from hourly if current block is absent
    if hourly_times:
        hourly_units = payload.get("hourly_units") if isinstance(payload.get("hourly_units"), dict) else {}
        for param_key, (canonical, unit) in OME_AIR_QUALITY_PARAMETERS.items():
            series = hourly.get(param_key)
            if not isinstance(series, list):
                continue
            for idx in range(min(len(hourly_times), len(series)) - 1, -1, -1):
                if series[idx] is not None:
                    ts_iso = normalize_timestamp(hourly_times[idx])
                    if ts_iso is None:
                        continue
                    norm = _normalize_one(
                        parameter=canonical,
                        value=series[idx],
                        unit=unit,
                        original_unit=hourly_units.get(param_key),
                        observation_ts=ts_iso,
                        data_type="modelled",
                        measurement_type="MODELLED",
                        provider=provider_name,
                        source_metadata={
                            "provider_type": "air_quality_model",
                            "source_name": "Open-Meteo Air Quality (CAMS model-based, not official sensor)",
                        },
                        source_url=source_url,
                        latitude=latitude,
                        longitude=longitude,
                    )
                    if norm["ok"] and norm["record_dict"]:
                        records.append(norm["record_dict"])
                    break

    return records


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