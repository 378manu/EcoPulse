"""Pure deterministic intervention functions for the Digital Twin simulation engine.

All validation reads from the methodology registry; coefficients and caps
are NOT hardcoded. The functions are referentially transparent — given the
same inputs, they always produce the same outputs.

Intervention types:
- TREE_CANOPY: temperature reduction + pollutant reductions (capped)
- COOL_PAVEMENT: temperature reduction only
- TRAFFIC_REDUCTION: temperature reduction + pollutant reductions via traffic shares
- stacking: additive thermal + multiplicative pollutant
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .methodology import (
    MethodologyVersion,
    InterventionCoefficient,
    PollutantReductionCap,
    get_methodology,
    _intervention_coefficient,
)


@dataclass(frozen=True, slots=True)
class InterventionResult:
    """Result of applying one intervention to baseline parameters.

    Parameters
    ----------
    parameter_name: str
        Name of the parameter (e.g. "temperature", "pm25").
    baseline_value: float
        Original observed value before intervention.
    simulated_value: float
        Value after intervention applied.
    reduction_fraction: float
        For pollutants: fraction reduced (0 to 1). For temperature: °C delta
        (negative for cooling).
    unit: str
        Unit of the parameter.
    """
    parameter_name: str
    baseline_value: float
    simulated_value: float
    reduction_fraction: float
    unit: str


def _validate_intensity(intensity_pct: float, coeff: InterventionCoefficient) -> float:
    """Validate intensity against methodology bounds.

    Raises ``ValueError`` if the intensity is not a finite number or is
    outside the permitted bounds. Zero is always valid if bounds permit it.
    ``None`` is rejected rather than silently converted to a default.
    """
    # Reject None and non-numeric types (including bool) with a clear error.
    if isinstance(intensity_pct, bool) or not isinstance(intensity_pct, (int, float)):
        raise ValueError(
            f"Intensity must be a finite number, got {intensity_pct!r}"
        )
    if not math.isfinite(intensity_pct):
        raise ValueError(
            f"Intensity must be a finite number, got {intensity_pct!r}"
        )
    if intensity_pct < coeff.min_intensity or intensity_pct > coeff.max_intensity:
        raise ValueError(
            f"Intensity {intensity_pct}% outside bounds "
            f"[{coeff.min_intensity}, {coeff.max_intensity}]% "
            f"for coefficient {coeff.description}"
        )
    return intensity_pct


def _get_base_value(data: Dict) -> Optional[float]:
    """Extract a base numeric value from an aggregation dict.

    Preserves zero as a valid measurement; returns ``None`` only when
    neither ``mean`` nor ``value`` is present or when the value cannot be
    interpreted as a finite number.
    """
    base = data.get("mean")
    if base is None:
        base = data.get("value")
    if base is None:
        return None
    try:
        value = float(base)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    return value


def apply_tree_canopy(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply tree canopy intervention to baseline parameters.

    Thermal effects:
        ΔT = -0.05 * validated_intensity °C (applied to temperature,
        apparent_temperature). Negative delta = cooling.

    Pollutant effects:
        reduction_fraction = min(cap, coefficient * validated_intensity)
    Caps are read from the methodology registry.

    Parameters
    ----------
    baseline_params: dict
        Parameter aggregation dicts from aggregation service.
    intensity_pct: float
        Canopy increase percentage.
    methodology_version: MethodologyVersion
        Which methodology version to use.

    Returns
    -------
    dict
        Mapping of parameter names to ``InterventionResult``.
    """
    config = get_methodology(methodology_version)
    tc = config.tree_canopy
    caps = config.tree_canopy_caps
    intensity = _validate_intensity(intensity_pct, tc["temp_reduction_per_pct"])

    results: Dict[str, InterventionResult] = {}
    # Temperature reduction (applies to temperature & apparent_temperature)
    # Thermal delta is NEGATIVE (cooling)
    temp_delta = -tc["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )

    # Pollutant reductions: reduction_fraction = min(cap, coefficient * validated_intensity)
    # Caps read from methodology registry
    for param, coeff in [
        ("pm25", tc["pm25_reduction"]),
        ("pm10", tc["pm10_reduction"]),
        ("no2", tc["no2_reduction"]),
    ]:
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                cap: PollutantReductionCap = caps[param]
                reduction = min(cap.max_fraction, coeff.value * intensity)
                simulated = base * (1.0 - reduction)
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=max(0.0, simulated),
                    reduction_fraction=reduction,  # positive fraction for pollutant reduction
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    return results


def apply_cool_pavement(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply cool pavement intervention.

    Thermal effect:
        ΔT = -0.025 * validated_intensity °C (temperature, apparent_temperature).
    Negative delta = cooling. No direct pollutant reduction.

    Parameters
    ----------
    baseline_params: dict
        Parameter aggregation dicts from aggregation service.
    intensity_pct: float
        Cool pavement coverage percentage.
    methodology_version: MethodologyVersion
        Which methodology version to use.

    Returns
    -------
    dict
        Mapping of parameter names to ``InterventionResult``.
    """
    config = get_methodology(methodology_version)
    cp = config.cool_pavement
    intensity = _validate_intensity(intensity_pct, cp["temp_reduction_per_pct"])

    results: Dict[str, InterventionResult] = {}
    temp_delta = -cp["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )
    return results


def apply_traffic_reduction(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply traffic reduction intervention.

    Thermal effect:
        ΔT = -0.005 * validated_intensity °C (temperature, apparent_temperature).
    Negative delta = cooling.

    Pollutant effects (traffic-attributed):
        simulated = baseline * (1 - local_traffic_share * traffic_reduction_fraction)
    SO2 and O3 unchanged.

    Parameters
    ----------
    baseline_params: dict
        Parameter aggregation dicts from aggregation service.
    intensity_pct: float
        Traffic reduction percentage.
    methodology_version: MethodologyVersion
        Which methodology version to use.

    Returns
    -------
    dict
        Mapping of parameter names to ``InterventionResult``.
    """
    config = get_methodology(methodology_version)
    tr = config.traffic_reduction
    intensity = _validate_intensity(intensity_pct, tr["temp_reduction_per_pct"])

    results: Dict[str, InterventionResult] = {}
    # Temperature reduction (negative delta)
    temp_delta = -tr["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )

    # Pollutant-specific traffic attribution
    shares = tr["local_traffic_share"]
    traffic_fraction = intensity / 100.0
    for param, share_coeff in shares.items():
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                reduction = share_coeff.value * traffic_fraction
                simulated = base * (1.0 - reduction)
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=max(0.0, simulated),
                    reduction_fraction=reduction,  # positive fraction for pollutant reduction
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    # SO2 and O3 unchanged
    for param in ("so2", "o3"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base,
                    reduction_fraction=0.0,
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    return results


def stack_interventions(
    baseline_params: Dict[str, Dict],
    interventions: List[Dict],
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, Dict]:
    """Apply multiple interventions with correct stacking order.

    Thermal effects: additive (sum of negative deltas), then apply
    -4.5°C cap.

    Pollutant effects: multiplicative (product of (1 - reduction_fraction)).

    Returns simulated parameters dict matching baseline_params structure.
    The function validates all interventions before processing and raises
    ``ValueError`` for unknown types, missing intensity, or non-finite values.

    Parameters
    ----------
    baseline_params: dict
        Baseline parameter aggregation dicts.
    interventions: list[dict]
        List of intervention dicts, each with ``"type"`` and ``"intensity_pct"``.
    methodology_version: MethodologyVersion
        Which methodology version to use.

    Returns
    -------
    dict
        Simulated parameters with the same structure as ``baseline_params``
        but with simulated mean/value fields.
    """
    config = get_methodology(methodology_version)

    # Validate all interventions before processing
    valid_types = {"tree_canopy", "cool_pavement", "traffic_reduction"}
    for iv in interventions:
        iv_type = iv.get("type")
        if iv_type not in valid_types:
            raise ValueError(
                f"Unknown intervention type: {iv_type!r}. "
                f"Valid types: {sorted(valid_types)}"
            )
        intensity = iv.get("intensity_pct")
        if intensity is None:
            raise ValueError(
                f"Missing 'intensity_pct' for intervention {iv_type!r}"
            )
        if isinstance(intensity, bool) or not isinstance(intensity, (int, float)):
            raise ValueError(
                f"Intensity must be a finite number, got {intensity!r}"
            )
        if not math.isfinite(intensity):
            raise ValueError(
                f"Intensity must be a finite number, got {intensity!r}"
            )
        if intensity < 0 or intensity > 100:
            raise ValueError(
                f"Intensity {intensity}% out of range [0, 100]% for {iv_type!r}"
            )

    # Step 1: Collect thermal deltas from each intervention
    thermal_deltas: Dict[str, float] = {}  # param -> total °C delta (negative = cooling)
    pollutant_reductions: Dict[str, List[float]] = {}  # param -> list of reduction fractions

    for iv in interventions:
        iv_type = iv["type"]
        intensity = iv["intensity_pct"]

        if iv_type == "tree_canopy":
            res = apply_tree_canopy(baseline_params, intensity, methodology_version)
        elif iv_type == "cool_pavement":
            res = apply_cool_pavement(baseline_params, intensity, methodology_version)
        elif iv_type == "traffic_reduction":
            res = apply_traffic_reduction(baseline_params, intensity, methodology_version)
        else:
            # This should never happen due to validation above
            raise ValueError(f"Unsupported intervention type: {iv_type!r}")

        for param, ir in res.items():
            if param in ("temperature", "apparent_temperature"):
                # Thermal deltas are NEGATIVE (cooling)
                thermal_deltas[param] = thermal_deltas.get(param, 0.0) + ir.reduction_fraction
            else:
                if ir.reduction_fraction > 0:
                    pollutant_reductions.setdefault(param, []).append(ir.reduction_fraction)

    # Step 2: Apply combined thermal cap (-4.5°C)
    # thermal_deltas are NEGATIVE; cap at -4.5 (more negative = more cooling,
    # so max(-4.5, delta) keeps the delta from exceeding the cooling limit)
    for param in ("temperature", "apparent_temperature"):
        total_delta = thermal_deltas.get(param, 0.0)
        capped_delta = max(total_delta, config.combined_thermal_cap_celsius)  # -4.5 is the floor
        thermal_deltas[param] = capped_delta

    # Step 3: Build simulated parameters
    simulated_params: Dict[str, Dict] = {}
    for param, base_dict in baseline_params.items():
        base_val = _get_base_value(base_dict)
        if base_val is None:
            simulated_params[param] = base_dict.copy()
            continue

        unit = base_dict.get("unit", "")
        simulated_val = base_val

        if param in thermal_deltas:
            # thermal_deltas are NEGATIVE; adding reduces temperature
            simulated_val += thermal_deltas[param]
        elif param in pollutant_reductions:
            # Multiplicative stacking of pollutant reductions
            total_reduction = 1.0
            for rf in pollutant_reductions[param]:
                total_reduction *= (1.0 - rf)
            simulated_val = max(0.0, base_val * total_reduction)

        simulated_params[param] = {
            **base_dict,
            "mean": simulated_val,
            "value": simulated_val,
        }

    return simulated_params
