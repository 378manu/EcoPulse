"""Context-Aware Environmental Guidance service (Feature 6).

Adapts the wording and ordering of existing deterministic Feature 7
recommendations using optional, non-sensitive user preferences
(``outdoor_activity_level``, ``outdoor_time_band``, ``travel_mode``).

Safety & integrity invariants:
- Reuses ``evaluate_recommendations`` as the sole source of truth for rules and thresholds.
- Never modifies environmental measurements, risk scores, CSI, or thresholds.
- Never removes or invents ``rule_id`` values.
- Never performs medical diagnoses, disease predictions, or medication advice.
- Never reads or sends sensitive health-related profile fields to any LLM.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.app.models.user_profile import UserProfile
from backend.app.services.recommendations import evaluate_recommendations

GUIDANCE_DISCLAIMER = (
    "General environmental guidance based on current environmental conditions "
    "and your optional preferences. Not medical advice."
)

_PRIORITY_RANK = {"high": 0, "moderate": 1, "low": 2, "info": 3}

# Categories prioritized when user spends substantial time outdoors or travels actively
_OUTDOOR_EXPOSURE_CATEGORIES = {
    "Combined Stress",
    "Air Quality",
    "Heat & Climate",
    "UV Exposure",
    "Weather",
}

_ACTIVITY_PHRASES = {
    "high": (
        "If you plan a long walk or cycle, consider a shorter route or a later time "
        "when conditions are more favourable."
    ),
    "low": (
        "If you need to go outdoors, check the latest environmental conditions "
        "before travelling."
    ),
}

_TRAVEL_PHRASES = {
    "walking": (
        "Consider available walking routes with more green-space coverage, "
        "where reliable information exists."
    ),
    "cycling": (
        "Consider alternative cycling routes with lower estimated environmental exposure, "
        "where data supports the comparison."
    ),
    "public_transport": (
        "If waiting outdoors at transit stops, shaded or sheltered areas may reduce direct exposure."
    ),
    "vehicle": (
        "Keeping vehicle ventilation on recirculate in heavy traffic corridors may reduce indoor exhaust intake."
    ),
}

_DURATION_PHRASES = {
    "over_3_hours": (
        "Consider breaking longer outdoor periods into shorter activities when "
        "environmental conditions are unfavourable."
    ),
    "1_to_3_hours": (
        "For moderate outdoor plans, pacing breaks indoors or in shade helps reduce sustained exposure."
    ),
}


def _tailor_message(
    rec: Dict[str, Any],
    activity_level: Optional[str],
    time_band: Optional[str],
    travel_mode: Optional[str],
) -> tuple[str, List[str]]:
    """Return adapted non-medical message + list of preference keys used."""
    base_action = str(rec.get("action") or "").strip()
    rule_id = rec.get("rule_id")
    category = rec.get("category")

    if rule_id == "R_PARTIAL_DATA_NOTICE":
        return base_action, []

    notes: List[str] = []
    used: List[str] = []

    is_outdoor_hazard = category in _OUTDOOR_EXPOSURE_CATEGORIES
    is_baseline_normal = rule_id == "R_LOW_STRESS_NORMAL"

    if activity_level in _ACTIVITY_PHRASES and (is_outdoor_hazard or is_baseline_normal):
        notes.append(_ACTIVITY_PHRASES[activity_level])
        used.append(f"outdoor_activity_level:{activity_level}")

    if travel_mode in _TRAVEL_PHRASES and (
        category in {"Combined Stress", "Air Quality", "Heat & Climate", "Weather"}
        or is_baseline_normal
    ):
        notes.append(_TRAVEL_PHRASES[travel_mode])
        used.append(f"travel_mode:{travel_mode}")

    if time_band in _DURATION_PHRASES and is_outdoor_hazard:
        notes.append(_DURATION_PHRASES[time_band])
        used.append(f"outdoor_time_band:{time_band}")

    if not notes:
        return base_action, []

    return f"{base_action} {' '.join(notes)}", used


def _sort_key(
    item: Dict[str, Any],
    activity_level: Optional[str],
    time_band: Optional[str],
    travel_mode: Optional[str],
) -> tuple[int, int, str]:
    base_rank = _PRIORITY_RANK.get(item.get("priority", "info"), 99)
    cat = item.get("category")
    # For active outdoor users or long durations, surface air/heat/UV hazard guidance first within priority
    boost = 0
    if (
        activity_level == "high"
        or time_band == "over_3_hours"
        or travel_mode in {"walking", "cycling"}
    ):
        if cat in {"Combined Stress", "Air Quality", "Heat & Climate", "UV Exposure"}:
            boost = -1
    return (base_rank, boost, str(item.get("rule_id") or ""))


def generate_context_guidance(
    metrics: Dict[str, Optional[float]],
    *,
    air_risk_score: Optional[float] = None,
    heat_risk_score: Optional[float] = None,
    csi_score: Optional[float] = None,
    profile: Optional[UserProfile] = None,
    base_evaluation: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Produce standard or context-aware guidance from deterministic Feature 7 rules."""
    eval_result = base_evaluation or evaluate_recommendations(
        metrics=metrics,
        air_risk_score=air_risk_score,
        heat_risk_score=heat_risk_score,
        csi_score=csi_score,
    )
    recs = list(eval_result.get("recommendations") or [])

    if profile is None:
        guidance = [
            {
                "rule_id": r["rule_id"],
                "title": r["title"],
                "message": r["action"],
                "source": "existing_rule",
                "category": r["category"],
                "priority": r["priority"],
                "threshold_triggered": r["threshold_triggered"],
                "based_on": list(r.get("based_on") or []),
            }
            for r in recs
        ]
        return {
            "tailored": False,
            "preferences_applied": [],
            "config_version": eval_result.get("config_version", "rec-rules-v1"),
            "guidance": guidance,
            "rules_triggered": [g["rule_id"] for g in guidance],
            "missing_parameters": list(eval_result.get("missing_parameters") or []),
            "disclaimer": GUIDANCE_DISCLAIMER,
        }

    # Strictly read ONLY non-sensitive outdoor/travel preferences.
    activity_level = profile.outdoor_activity_level
    time_band = profile.outdoor_time_band
    travel_mode = profile.travel_mode

    preferences_applied: List[str] = []
    seen_prefs = set()
    guidance: List[Dict[str, Any]] = []

    for r in recs:
        msg, used = _tailor_message(r, activity_level, time_band, travel_mode)
        for u in used:
            if u not in seen_prefs:
                seen_prefs.add(u)
                preferences_applied.append(u)
        guidance.append(
            {
                "rule_id": r["rule_id"],
                "title": r["title"],
                "message": msg,
                "source": "existing_rule",
                "category": r["category"],
                "priority": r["priority"],
                "threshold_triggered": r["threshold_triggered"],
                "based_on": list(r.get("based_on") or []),
            }
        )

    guidance.sort(key=lambda item: _sort_key(item, activity_level, time_band, travel_mode))

    return {
        "tailored": bool(preferences_applied),
        "preferences_applied": preferences_applied,
        "config_version": eval_result.get("config_version", "rec-rules-v1"),
        "guidance": guidance,
        "rules_triggered": [g["rule_id"] for g in guidance],
        "missing_parameters": list(eval_result.get("missing_parameters") or []),
        "disclaimer": GUIDANCE_DISCLAIMER,
    }
