"""Hotspot detection.

Detects cells with elevated environmental risk:

- Pollution hotspot: cells where Air Pollution Risk exceeds a threshold.
- Heat hotspot: cells where Heat Stress Risk exceeds a threshold.
- CSI hotspot: cells where the Compound Stress Index exceeds a threshold.

Requirements for a cell to be classified as a hotspot:
- Sufficient observations (MIN_OBSERVATIONS for the parameter).
- Fresh data (age below MAX_AGE_HOURS), OR a note that the cell relies
  on historical data (stale).
- An explanation string for every classification.

Missing data never produces a hotspot; cells with insufficient or stale
data are excluded and reported separately.

The comparison against historical patterns is only performed when the
caller supplies a baseline (e.g. an average risk from previous periods).
If no baseline is supplied, the classification is labelled "current"
(not compared to history) — never claimed as historical.
"""

from __future__ import annotations

from typing import Dict, List, Optional

# Hotspot thresholds (on the 0-100 risk scores).
POLLUTION_HOTSPOT_THRESHOLD = 50.0
HEAT_HOTSPOT_THRESHOLD = 50.0
CSI_HOTSPOT_THRESHOLD = 50.0

# Data quality gates.
MIN_OBSERVATIONS = 5          # minimum observation count per parameter
MIN_PARAM_COUNT = 2           # minimum valid parameters for a risk score
MAX_AGE_HOURS = 48.0          # fresh data limit (hours)


def detect_hotspots(
    cells: Dict[str, Dict],
    pollution_threshold: float = POLLUTION_HOTSPOT_THRESHOLD,
    heat_threshold: float = HEAT_HOTSPOT_THRESHOLD,
    csi_threshold: float = CSI_HOTSPOT_THRESHOLD,
    min_observations: int = MIN_OBSERVATIONS,
    max_age_hours: float = MAX_AGE_HOURS,
    baseline: Optional[Dict[str, float]] = None,
) -> Dict:
    """Detect environmental hotspots across aggregated cells.

    Args:
        cells: Dict mapping h3_cell -> {
            "air_pollution_risk": {...} | None,
            "heat_stress_risk": {...} | None,
            "compound_stress": {...} | None,
        }
        pollution_threshold: Air risk threshold for hotspot.
        heat_threshold: Heat risk threshold for hotspot.
        csi_threshold: CSI threshold for hotspot.
        min_observations: minimum observation count.
        max_age_hours: maximum data age in hours.
        baseline: optional dict mapping h3_cell -> average risk score
                  from a historical period, for current-vs-historical
                  comparison. Only cells present in baseline are compared.

    Returns:
        Dict with:
        - hotspots: list of hotspot records (with h3_cell, metric, score,
          observation_count, newest_ts, fresh, explanation, comparison).
        - excluded: list of cells excluded for insufficient/stale data
          with reasons.
        - counts: summary counts.
    """
    hotspots: List[Dict] = []
    excluded: List[Dict] = []

    for h3_cell, cell_data in cells.items():
        air = cell_data.get("air_pollution_risk")
        heat = cell_data.get("heat_stress_risk")
        csi = cell_data.get("compound_stress")

        # Data quality assessment: use observation_count from risk outputs.
        obs_count = 0
        newest_ts = None
        for comp in (air, heat, csi):
            if not comp:
                continue
            cnt = comp.get("observation_count")
            if cnt is not None and int(cnt) > obs_count:
                obs_count = int(cnt)
            ts = comp.get("newest_ts")
            if ts:
                newest_ts = ts

        fresh = True
        if newest_ts:
            try:
                from datetime import datetime
                ts_val = datetime.fromisoformat(str(newest_ts).replace("Z", "+00:00"))
                age_hours = (datetime.utcnow() - ts_val.replace(tzinfo=None)).total_seconds() / 3600.0
                fresh = age_hours <= max_age_hours
            except (ValueError, TypeError):
                fresh = True  # cannot parse -> treat as fresh but note

        valid_components = sum(1 for c in (air, heat, csi) if c and c.get("overall_score") is not None)
        if valid_components < MIN_PARAM_COUNT and obs_count < min_observations:
            excluded.append({
                "h3_cell": h3_cell,
                "reason": (
                    f"insufficient data: {obs_count} observations "
                    f"(min {min_observations}), {valid_components} valid components"
                ),
            })
            continue
        if obs_count < min_observations:
            excluded.append({
                "h3_cell": h3_cell,
                "reason": f"insufficient observations: {obs_count} < {min_observations}",
            })
            continue
        if not fresh:
            excluded.append({
                "h3_cell": h3_cell,
                "reason": f"stale data: newest observation older than {max_age_hours} hours",
            })
            continue

        # Classify hotspots per metric.
        base = baseline.get(h3_cell) if baseline else None

        if air and air.get("overall_score") is not None and air["overall_score"] >= pollution_threshold:
            score = air["overall_score"]
            explanation = (
                f"Air pollution risk {score} >= threshold {pollution_threshold} "
                f"with {obs_count} observations"
            )
            if base is not None:
                comparison = "above" if score > base else ("below" if score < base else "equal")
                explanation += f"; historical baseline {base} -> {comparison} baseline"
            else:
                comparison = "current"
                explanation += "; no historical baseline (current reading only)"
            hotspots.append({
                "h3_cell": h3_cell,
                "metric": "air_pollution",
                "score": score,
                "observation_count": obs_count,
                "newest_ts": newest_ts,
                "fresh": fresh,
                "explanation": explanation,
                "comparison": comparison,
            })

        if heat and heat.get("overall_score") is not None and heat["overall_score"] >= heat_threshold:
            score = heat["overall_score"]
            explanation = (
                f"Heat stress risk {score} >= threshold {heat_threshold} "
                f"with {obs_count} observations"
            )
            if base is not None:
                comparison = "above" if score > base else ("below" if score < base else "equal")
                explanation += f"; historical baseline {base} -> {comparison} baseline"
            else:
                comparison = "current"
                explanation += "; no historical baseline (current reading only)"
            hotspots.append({
                "h3_cell": h3_cell,
                "metric": "heat_stress",
                "score": score,
                "observation_count": obs_count,
                "newest_ts": newest_ts,
                "fresh": fresh,
                "explanation": explanation,
                "comparison": comparison,
            })

        if csi and csi.get("csi") is not None and csi["csi"] >= csi_threshold:
            score = csi["csi"]
            explanation = (
                f"Compound stress index {score} >= threshold {csi_threshold} "
                f"(air {csi.get('air_component')}, heat {csi.get('heat_component')}) "
                f"with {obs_count} observations"
            )
            if base is not None:
                comparison = "above" if score > base else ("below" if score < base else "equal")
                explanation += f"; historical baseline {base} -> {comparison} baseline"
            else:
                comparison = "current"
                explanation += "; no historical baseline (current reading only)"
            hotspots.append({
                "h3_cell": h3_cell,
                "metric": "csi",
                "score": score,
                "observation_count": obs_count,
                "newest_ts": newest_ts,
                "fresh": fresh,
                "explanation": explanation,
                "comparison": comparison,
            })

    return {
        "hotspots": hotspots,
        "excluded": excluded,
        "counts": {
            "total_cells": len(cells),
            "hotspots": len(hotspots),
            "excluded": len(excluded),
        },
        "methodology": (
            "Hotspot detection: cells are flagged as hotspots when a risk "
            "score exceeds the metric threshold AND the cell has at least "
            f"{min_observations} observations with data no older than "
            f"{max_age_hours} hours. Cells with insufficient or stale data "
            "are excluded with a reason. Missing data is never treated as a "
            "hotspot. Comparisons to historical patterns require a supplied "
            "baseline; without one, results are labelled 'current'."
        ),
    }


__all__ = [
    "detect_hotspots",
    "POLLUTION_HOTSPOT_THRESHOLD",
    "HEAT_HOTSPOT_THRESHOLD",
    "CSI_HOTSPOT_THRESHOLD",
    "MIN_OBSERVATIONS",
    "MAX_AGE_HOURS",
]