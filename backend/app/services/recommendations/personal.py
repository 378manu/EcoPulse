"""Personal Recommendation Engine (separate preference layer).

Imports the general engine output from ``.rules`` without duplicating any
thresholds or rules. Rewords and reorders existing general precautions using
ONLY three optional preference fields:
- ``outdoor_activity_level`` (low / moderate / high)
- ``outdoor_time_band`` (under_1_hour / 1_to_3_hours / over_3_hours)
- ``travel_mode`` (walking / cycling / public_transport / vehicle)

Hard safety guarantees:
- Never reads or uses health conditions, symptoms, medications, sensitivities, or age.
- Never adds new recommendations or removes source ``rule_id`` values.
- Never says or implies that a person will become ill.
- If no profile preferences are provided, returns the general list unchanged
  with ``personalised: False``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from .rules import PRIORITY_ORDER, evaluate_recommendations

PERSONAL_DISCLAIMER = (
    "General guidance based on environmental conditions and your optional preferences. "
    "Not medical advice."
)

_AIR_RULE_IDS = {
    "R_COMBINED_POLLUTION_HEAT",
    "R_ELEVATED_PM25",
    "R_ELEVATED_AIR_POLLUTION",
}
_HEAT_RULE_IDS = {
    "R_COMBINED_POLLUTION_HEAT",
    "R_HIGH_HEAT_HUMIDITY",
    "R_HIGH_TEMPERATURE",
}
_AIR_OR_HEAT_RULE_IDS = _AIR_RULE_IDS | _HEAT_RULE_IDS

_ALLOWED_PREF_KEYS = {
    "outdoor_activity_level",
    "outdoor_time_band",
    "travel_mode",
}


def _extract_safe_preferences(profile: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Optional[str]]]:
    """Read ONLY outdoor_activity_level, outdoor_time_band, and travel_mode."""
    if profile is None:
        return None
    prefs = {
        key: (profile.get(key) if isinstance(profile, Mapping) else None)
        for key in _ALLOWED_PREF_KEYS
    }
    return {
        "outdoor_activity_level": prefs.get("outdoor_activity_level"),
        "outdoor_time_band": prefs.get("outdoor_time_band"),
        "travel_mode": prefs.get("travel_mode"),
    }


def _reword_item(
    item: Dict[str, Any],
    activity: Optional[str],
    time_band: Optional[str],
    travel_mode: Optional[str],
) -> tuple[str, bool]:
    """Adjust wording only (never add new recommendations or health claims)."""
    rule_id = item["rule_id"]
    base_action = str(item["action"]).strip()

    # Keep missing-data notice strictly as-is
    if rule_id == "R_PARTIAL_DATA_NOTICE":
        return base_action, False

    # Low activity + under 1 hour -> keep general wording
    if activity == "low" and time_band == "under_1_hour" and travel_mode not in {"walking", "cycling", "vehicle", "public_transport"}:
        return base_action, False

    is_air = rule_id in _AIR_RULE_IDS
    is_heat = rule_id in _HEAT_RULE_IDS
    is_air_or_heat = rule_id in _AIR_OR_HEAT_RULE_IDS

    extra_phrases: List[str] = []

    if is_air_or_heat and (activity == "high" or time_band == "over_3_hours"):
        extra_phrases.append(
            "If you spend a long time outdoors today, consider shorter stretches and cooler breaks."
        )

    if is_air and travel_mode in {"walking", "cycling"}:
        extra_phrases.append(
            "If you walk or cycle, consider a quieter route or a later time."
        )

    if travel_mode in {"vehicle", "public_transport"} and (is_air or is_heat):
        # Reduce prolonged outdoor-route phrasing while preserving the general precaution
        reduced = (
            base_action.replace("Prefer indoor or low-traffic routes and monitor updates before extended outdoor exercise.", "Keep indoor/cabin ventilation comfortable and monitor environmental updates along your trip.")
            .replace("avoid high-traffic roadsides, and keep indoor windows closed during peak pollution.", "keep vehicle or transit windows closed where possible during peak pollution.")
        )
        if reduced != base_action:
            return f"{reduced} {' '.join(extra_phrases)}".strip(), True
        if not extra_phrases:
            return (
                f"{base_action} For transit or vehicle travel, outdoor exposure is typically shorter while waiting outdoors.",
                True,
            )

    if not extra_phrases:
        return base_action, False

    # When low + under_1_hour is paired with no air/heat overrides, extra_phrases is empty above
    return f"{base_action} {' '.join(extra_phrases)}".strip(), True


def evaluate_personal_recommendations(
    metrics: Dict[str, Optional[float]],
    *,
    air_risk_score: Optional[float] = None,
    heat_risk_score: Optional[float] = None,
    csi_score: Optional[float] = None,
    profile: Optional[Mapping[str, Any]] = None,
    general_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Apply non-medical preference wording/ordering onto General Engine output."""
    base = general_result or evaluate_recommendations(
        metrics=metrics,
        air_risk_score=air_risk_score,
        heat_risk_score=heat_risk_score,
        csi_score=csi_score,
    )
    general_items = list(base.get("recommendations") or [])

    safe_prefs = _extract_safe_preferences(profile)
    if safe_prefs is None:
        return {
            "personalised": False,
            "config_version": base.get("config_version", "rec-rules-v1"),
            "recommendations": [
                {
                    "rule_id": r["rule_id"],
                    "source_rule_id": r["rule_id"],
                    "source": "general_engine",
                    "adjusted": False,
                    "adjustment_label": None,
                    "rule_name": r["rule_name"],
                    "category": r["category"],
                    "priority": r["priority"],
                    "title": r["title"],
                    "action": r["action"],
                    "evidence": r.get("evidence"),
                    "threshold_triggered": r["threshold_triggered"],
                    "based_on": list(r.get("based_on") or []),
                }
                for r in general_items
            ],
            "rules_triggered": [r["rule_id"] for r in general_items],
            "missing_parameters": list(base.get("missing_parameters") or []),
            "disclaimer": PERSONAL_DISCLAIMER,
        }

    activity = safe_prefs["outdoor_activity_level"]
    time_band = safe_prefs["outdoor_time_band"]
    travel_mode = safe_prefs["travel_mode"]

    promote_air_heat = activity == "high" or time_band == "over_3_hours"

    personal_items: List[Dict[str, Any]] = []
    for r in general_items:
        new_action, changed = _reword_item(r, activity, time_band, travel_mode)
        personal_items.append(
            {
                "rule_id": r["rule_id"],
                "source_rule_id": r["rule_id"],
                "source": "general_engine",
                "adjusted": changed,
                "adjustment_label": "Adjusted from general guidance" if changed else None,
                "rule_name": r["rule_name"],
                "category": r["category"],
                "priority": r["priority"],
                "title": r["title"],
                "action": new_action,
                "evidence": r.get("evidence"),
                "threshold_triggered": r["threshold_triggered"],
                "based_on": list(r.get("based_on") or []),
            }
        )

    if promote_air_heat:
        def _personal_sort_key(item: Dict[str, Any]) -> tuple[int, int, str]:
            is_promoted = 0 if item["rule_id"] in _AIR_OR_HEAT_RULE_IDS else 1
            return (is_promoted, PRIORITY_ORDER.get(item["priority"], 99), item["rule_id"])

        reordered = sorted(personal_items, key=_personal_sort_key)
        # Mark promoted items if order changed relative to general list
        if [i["rule_id"] for i in reordered] != [i["rule_id"] for i in personal_items]:
            for i in reordered:
                if i["rule_id"] in _AIR_OR_HEAT_RULE_IDS:
                    i["adjusted"] = True
                    i["adjustment_label"] = "Adjusted from general guidance"
        personal_items = reordered

    return {
        "personalised": True,
        "config_version": base.get("config_version", "rec-rules-v1"),
        "recommendations": personal_items,
        "rules_triggered": [r["rule_id"] for r in personal_items],
        "missing_parameters": list(base.get("missing_parameters") or []),
        "disclaimer": PERSONAL_DISCLAIMER,
    }
