"""General Recommendation Engine (Feature 7 — profile-free environmental rules).

All thresholds and rule templates are loaded from
``backend/app/config/recommendation_rules.json``.
Produces one coordinated, prioritized action list using ONLY environmental data
and backend risk/CSI scores. Never uses profile data or AI to decide actions,
and never fabricates missing data.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

RECOMMENDATION_CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "recommendation_rules.json"
)

PRIORITY_ORDER = {"high": 0, "moderate": 1, "low": 2, "info": 3}


@lru_cache(maxsize=1)
def load_recommendation_config() -> Dict[str, Any]:
    """Load recommendation thresholds and rule definitions from JSON config."""
    with RECOMMENDATION_CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _num(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if num != num or num in (float("inf"), float("-inf")):
        return None
    return num


def _make_item(
    rule_id: str,
    rules_cfg: Dict[str, Any],
    threshold_triggered: str,
    based_on: List[str],
    priority_override: Optional[str] = None,
    evidence: Optional[str] = None,
) -> Dict[str, Any]:
    rule = rules_cfg[rule_id]
    return {
        "rule_id": rule_id,
        "rule_name": rule["name"],
        "category": rule["category"],
        "priority": priority_override or rule["priority"],
        "title": rule["title"],
        "action": rule["action"],
        "evidence": evidence,
        "threshold_triggered": threshold_triggered,
        "based_on": based_on,
    }


def evaluate_recommendations(
    metrics: Dict[str, Optional[float]],
    air_risk_score: Optional[float] = None,
    heat_risk_score: Optional[float] = None,
    csi_score: Optional[float] = None,
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Evaluate deterministic environmental rules and return one coordinated action list.

    Args:
        metrics: Mapping of canonical parameter names (``pm2.5``/``pm25``, ``pm10``,
                 ``no2``, ``co``, ``temperature``, ``apparent_temperature``,
                 ``relative_humidity``, ``uv_index``, ``rainfall``, ``wind_speed``)
                 to numeric values or ``None``.
        air_risk_score: Optional 0-100 air pollution risk score.
        heat_risk_score: Optional 0-100 heat stress risk score.
        csi_score: Optional 0-100 Compound Stress Index score.
        config: Optional override config dict (defaults to JSON config file).

    Returns:
        Dict with ``config_version``, ``recommendations`` (coordinated list),
        ``rules_triggered`` (list of rule IDs), ``missing_parameters``, and
        ``disclaimer``.
    """
    cfg = config or load_recommendation_config()
    t = cfg["thresholds"]
    rules_cfg = cfg["rules"]

    pm25 = _num(metrics.get("pm2.5") if "pm2.5" in metrics else metrics.get("pm25"))
    pm10 = _num(metrics.get("pm10"))
    no2 = _num(metrics.get("no2"))
    o3 = _num(metrics.get("o3"))
    temp = _num(metrics.get("temperature"))
    app_temp = _num(metrics.get("apparent_temperature"))
    humidity = _num(metrics.get("relative_humidity"))
    uv_index = _num(metrics.get("uv_index"))
    rainfall = _num(metrics.get("rainfall"))
    wind_speed = _num(metrics.get("wind_speed"))

    air_risk = _num(air_risk_score)
    heat_risk = _num(heat_risk_score)
    csi = _num(csi_score)

    expected_keys = [
        ("pm2.5", pm25),
        ("pm10", pm10),
        ("no2", no2),
        ("temperature", temp),
        ("apparent_temperature", app_temp),
        ("relative_humidity", humidity),
        ("uv_index", uv_index),
        ("rainfall", rainfall),
        ("wind_speed", wind_speed),
    ]
    missing_params = [name for name, val in expected_keys if val is None]
    available_count = len(expected_keys) - len(missing_params)

    # Condition flags
    elevated_pm25 = pm25 is not None and pm25 >= t["pm25_elevated_ug_m3"]
    elevated_other_air = (
        (pm10 is not None and pm10 >= t["pm10_elevated_ug_m3"])
        or (no2 is not None and no2 >= t["no2_elevated_ug_m3"])
        or (air_risk is not None and air_risk >= t["air_risk_elevated"])
    )
    elevated_air = elevated_pm25 or elevated_other_air

    effective_temp = (
        max(v for v in (temp, app_temp) if v is not None)
        if (temp is not None or app_temp is not None)
        else None
    )
    high_temp = (
        (temp is not None and temp >= t["temperature_high_c"])
        or (app_temp is not None and app_temp >= t["apparent_temperature_high_c"])
    )
    high_humidity = humidity is not None and humidity >= t["humidity_high_pct"]
    elevated_heat = high_temp or (heat_risk is not None and heat_risk >= t["heat_risk_elevated"])

    high_uv = uv_index is not None and uv_index >= t["uv_index_high"]
    heavy_rain = rainfall is not None and rainfall >= t["rainfall_heavy_mm"]
    high_wind = wind_speed is not None and wind_speed >= t["wind_speed_high_kmh"]

    combined_pollution_heat = (elevated_air and elevated_heat) or (
        csi is not None and csi >= t["csi_elevated"] and elevated_air and elevated_heat
    )

    actions: List[Dict[str, Any]] = []

    # 1. Combined pollution + heat takes top coordination priority
    if combined_pollution_heat:
        reasons = []
        evidence_parts = []
        based_on = []
        if pm25 is not None and pm25 >= t["pm25_elevated_ug_m3"]:
            reasons.append(f"PM2.5 {pm25:.1f} >= {t['pm25_elevated_ug_m3']} µg/m³")
            evidence_parts.append(f"PM2.5: {pm25:.1f} µg/m³")
            based_on.append("pm2.5")
        elif air_risk is not None and air_risk >= t["air_risk_elevated"]:
            reasons.append(f"Air risk {air_risk:.1f} >= {t['air_risk_elevated']}")
            evidence_parts.append(f"Air Risk: {air_risk:.1f}")
            based_on.append("air_risk")
        else:
            reasons.append("elevated air pollutants")
            if pm10 is not None:
                evidence_parts.append(f"PM10: {pm10:.1f} µg/m³")
            elif no2 is not None:
                evidence_parts.append(f"NO2: {no2:.1f} µg/m³")
            based_on.append("air_quality")

        if effective_temp is not None and high_temp:
            reasons.append(f"Temp/apparent {effective_temp:.1f}°C")
            evidence_parts.append(f"Temperature: {effective_temp:.1f} °C")
            based_on.append("temperature")
        elif heat_risk is not None and heat_risk >= t["heat_risk_elevated"]:
            reasons.append(f"Heat risk {heat_risk:.1f} >= {t['heat_risk_elevated']}")
            evidence_parts.append(f"Heat Risk: {heat_risk:.1f}")
            based_on.append("heat_risk")

        if csi is not None:
            reasons.append(f"CSI {csi:.1f}")
            evidence_parts.append(f"CSI: {csi:.1f}")
            based_on.append("csi")

        actions.append(
            _make_item(
                "R_COMBINED_POLLUTION_HEAT",
                rules_cfg,
                "; ".join(reasons),
                based_on,
                evidence=", ".join(evidence_parts) if evidence_parts else None,
            )
        )
    else:
        # 2. Individual air quality rules (when not already unified under combined rule)
        if elevated_pm25:
            prio = "high" if pm25 >= t["pm25_high_ug_m3"] else "moderate"
            actions.append(
                _make_item(
                    "R_ELEVATED_PM25",
                    rules_cfg,
                    f"PM2.5 {pm25:.1f} µg/m³ >= {t['pm25_elevated_ug_m3']} µg/m³",
                    ["pm2.5"],
                    priority_override=prio,
                    evidence=f"PM2.5: {pm25:.1f} µg/m³",
                )
            )
        elif elevated_other_air:
            parts = []
            ev_parts = []
            based = []
            if pm10 is not None and pm10 >= t["pm10_elevated_ug_m3"]:
                parts.append(f"PM10 {pm10:.1f} >= {t['pm10_elevated_ug_m3']} µg/m³")
                ev_parts.append(f"PM10: {pm10:.1f} µg/m³")
                based.append("pm10")
            if no2 is not None and no2 >= t["no2_elevated_ug_m3"]:
                parts.append(f"NO2 {no2:.1f} >= {t['no2_elevated_ug_m3']} µg/m³")
                ev_parts.append(f"NO2: {no2:.1f} µg/m³")
                based.append("no2")
            if air_risk is not None and air_risk >= t["air_risk_elevated"]:
                parts.append(f"Air risk {air_risk:.1f} >= {t['air_risk_elevated']}")
                ev_parts.append(f"Air Risk: {air_risk:.1f}")
                if o3 is not None:
                    ev_parts.append(f"O3: {o3:.1f} µg/m³")
                based.append("air_risk")
            actions.append(
                _make_item(
                    "R_ELEVATED_AIR_POLLUTION",
                    rules_cfg,
                    "; ".join(parts),
                    based,
                    evidence=", ".join(ev_parts) if ev_parts else None,
                )
            )

        # 3. Individual heat rules
        if high_temp and high_humidity:
            actions.append(
                _make_item(
                    "R_HIGH_HEAT_HUMIDITY",
                    rules_cfg,
                    (
                        f"Temp/apparent {effective_temp:.1f}°C >= {t['temperature_high_c']}°C "
                        f"and humidity {humidity:.0f}% >= {t['humidity_high_pct']}%"
                    ),
                    ["temperature", "relative_humidity"],
                    evidence=f"Temperature: {effective_temp:.1f} °C, Humidity: {humidity:.0f}%",
                )
            )
        elif elevated_heat:
            parts = []
            ev_parts = []
            based = []
            if temp is not None and temp >= t["temperature_high_c"]:
                parts.append(f"Temperature {temp:.1f}°C >= {t['temperature_high_c']}°C")
                ev_parts.append(f"Temperature: {temp:.1f} °C")
                based.append("temperature")
            if app_temp is not None and app_temp >= t["apparent_temperature_high_c"]:
                parts.append(f"Apparent temp {app_temp:.1f}°C >= {t['apparent_temperature_high_c']}°C")
                ev_parts.append(f"Apparent Temp: {app_temp:.1f} °C")
                based.append("apparent_temperature")
            if heat_risk is not None and heat_risk >= t["heat_risk_elevated"]:
                if not parts:
                    parts.append(f"Heat risk {heat_risk:.1f} >= {t['heat_risk_elevated']}")
                    based.append("heat_risk")
                ev_parts.append(f"Heat Risk: {heat_risk:.1f}")
            prio = "high" if (temp is not None and temp >= t["temperature_extreme_c"]) else "moderate"
            actions.append(
                _make_item(
                    "R_HIGH_TEMPERATURE",
                    rules_cfg,
                    "; ".join(parts),
                    based,
                    priority_override=prio,
                    evidence=", ".join(ev_parts) if ev_parts else None,
                )
            )

    # 4. UV exposure rule (independent hazard)
    if high_uv:
        prio = "high" if uv_index >= t["uv_index_very_high"] else "moderate"
        actions.append(
            _make_item(
                "R_HIGH_UV",
                rules_cfg,
                f"UV index {uv_index:.1f} >= {t['uv_index_high']}",
                ["uv_index"],
                priority_override=prio,
                evidence=f"UV Index: {uv_index:.1f}",
            )
        )

    # 5. Rainfall / wind rules
    if heavy_rain:
        actions.append(
            _make_item(
                "R_HEAVY_RAINFALL",
                rules_cfg,
                f"Rainfall {rainfall:.1f} mm >= {t['rainfall_heavy_mm']} mm",
                ["rainfall"],
                evidence=f"Rainfall: {rainfall:.1f} mm",
            )
        )

    if high_wind:
        actions.append(
            _make_item(
                "R_HIGH_WIND",
                rules_cfg,
                f"Wind speed {wind_speed:.1f} km/h >= {t['wind_speed_high_kmh']} km/h",
                ["wind_speed"],
                evidence=f"Wind Speed: {wind_speed:.1f} km/h",
            )
        )

    # 6. Baseline normal notice ONLY if we have available data and no hazard rules fired
    if not actions and available_count > 0:
        normal_ev = []
        if air_risk is not None:
            normal_ev.append(f"Air Risk: {air_risk:.1f}")
        elif pm25 is not None:
            normal_ev.append(f"PM2.5: {pm25:.1f} µg/m³")
        if heat_risk is not None:
            normal_ev.append(f"Heat Risk: {heat_risk:.1f}")
        elif temp is not None:
            normal_ev.append(f"Temperature: {temp:.1f} °C")
        actions.append(
            _make_item(
                "R_LOW_STRESS_NORMAL",
                rules_cfg,
                f"All {available_count} available indicators below alert thresholds",
                [name for name, val in expected_keys if val is not None],
                evidence=", ".join(normal_ev) if normal_ev else None,
            )
        )

    # 7. Partial/missing data notice (never imply missing indicators are safe)
    if missing_params:
        actions.append(
            _make_item(
                "R_PARTIAL_DATA_NOTICE",
                rules_cfg,
                f"Missing/unavailable parameters: {', '.join(missing_params)}",
                missing_params,
                evidence=f"Unavailable: {', '.join(missing_params)}",
            )
        )

    # Deterministic priority sorting
    actions.sort(key=lambda item: (PRIORITY_ORDER.get(item["priority"], 99), item["rule_id"]))

    return {
        "config_version": cfg.get("version", "rec-rules-v1"),
        "recommendations": actions,
        "rules_triggered": [a["rule_id"] for a in actions],
        "missing_parameters": missing_params,
        "disclaimer": "Rule-based informational recommendations only. Not medical advice.",
    }
