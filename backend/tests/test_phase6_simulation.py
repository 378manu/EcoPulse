"""Phase 6.3 Digital Twin Simulation Engine tests (synthetic data, no DB required).

Run with: python backend/tests/test_phase6_simulation.py
"""

import os
import sys
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch, PropertyMock

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from backend.app.services.simulation.methodology import (
    MethodologyVersion,
    InterventionCoefficient,
    PollutantReductionCap,
    MethodologyConfig,
    get_methodology,
    list_methodologies,
)
from backend.app.services.simulation.interventions import (
    InterventionResult,
    _validate_intensity,
    _get_base_value,
    apply_tree_canopy,
    apply_cool_pavement,
    apply_traffic_reduction,
    stack_interventions,
)
from backend.app.services.simulation.engine import (
    ProvenanceClass,
    BaselineReadinessState,
    ComponentReadiness,
    CellBaseline,
    SimulationSnapshots,
    _extract_provenance,
    _assess_component_readiness,
    classify_cell_readiness,
    extract_baseline_from_aggregations,
    build_snapshots,
    _deep_freeze,
    _make_no_baseline_cell,
    _aggregate_readiness,
    _classify_data,
    run_simulation,
)

passed = 0
failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        print(f"PASS  {name}")
        passed += 1
    else:
        print(f"FAIL  {name}")
        failed += 1


# ========================================================================
# METHODOLOGY REGISTRY TESTS
# ========================================================================

def test_methodology_version_exists():
    check("methodology version DT_V1_0 exists", MethodologyVersion.DT_V1_0 == "dt-v1.0")


def test_methodology_registry_returns_config():
    config = get_methodology(MethodologyVersion.DT_V1_0)
    check("get_methodology returns MethodologyConfig", isinstance(config, MethodologyConfig))
    check("config version matches", config.version == MethodologyVersion.DT_V1_0)


def test_methodology_coefficients_structure():
    config = get_methodology()
    # Tree canopy
    tc = config.tree_canopy
    check("tree_canopy has temp_reduction_per_pct", "temp_reduction_per_pct" in tc)
    check("tree_canopy temp coeff value 0.05", tc["temp_reduction_per_pct"].value == 0.05)
    check("tree_canopy temp bounds 0-50", tc["temp_reduction_per_pct"].min_intensity == 0.0 and tc["temp_reduction_per_pct"].max_intensity == 50.0)
    check("tree_canopy has pm25_reduction", "pm25_reduction" in tc)
    check("tree_canopy has pm10_reduction", "pm10_reduction" in tc)
    check("tree_canopy has no2_reduction", "no2_reduction" in tc)
    # Cool pavement
    cp = config.cool_pavement
    check("cool_pavement has temp_reduction_per_pct", "temp_reduction_per_pct" in cp)
    check("cool_pavement temp coeff value 0.025", cp["temp_reduction_per_pct"].value == 0.025)
    check("cool_pavement bounds 0-100", cp["temp_reduction_per_pct"].min_intensity == 0.0 and cp["temp_reduction_per_pct"].max_intensity == 100.0)
    # Traffic reduction
    tr = config.traffic_reduction
    check("traffic_reduction has temp_reduction_per_pct", "temp_reduction_per_pct" in tr)
    check("traffic_reduction temp coeff value 0.005", tr["temp_reduction_per_pct"].value == 0.005)
    check("traffic_reduction bounds 0-80", tr["temp_reduction_per_pct"].min_intensity == 0.0 and tr["temp_reduction_per_pct"].max_intensity == 80.0)
    check("traffic_reduction has local_traffic_share", "local_traffic_share" in tr)
    check("local_traffic_share has no2 0.60", tr["local_traffic_share"]["no2"].value == 0.60)
    check("local_traffic_share has co 0.65", tr["local_traffic_share"]["co"].value == 0.65)
    check("local_traffic_share has pm25 0.30", tr["local_traffic_share"]["pm25"].value == 0.30)
    check("local_traffic_share has pm10 0.25", tr["local_traffic_share"]["pm10"].value == 0.25)


def test_methodology_caps():
    config = get_methodology()
    caps = config.tree_canopy_caps
    check("pm25 cap 0.15", caps["pm25"].max_fraction == 0.15)
    check("pm10 cap 0.20", caps["pm10"].max_fraction == 0.20)
    check("no2 cap 0.10", caps["no2"].max_fraction == 0.10)


def test_methodology_thermal_cap():
    config = get_methodology()
    check("combined thermal cap -4.5", config.combined_thermal_cap_celsius == -4.5)


def test_methodology_immutability():
    """Config should be frozen dataclass - attempts to modify should fail."""
    config = get_methodology()
    try:
        config.version = "modified"
        check("config frozen - modification rejected", False)
    except Exception:
        check("config frozen - modification rejected", True)


def test_list_methodologies():
    check("list_methodologies returns tuple", isinstance(list_methodologies(), tuple))
    check("list_methodologies contains DT_V1_0", MethodologyVersion.DT_V1_0 in list_methodologies())


# ========================================================================
# INTERVENTION VALIDATION TESTS
# ========================================================================

def test_validate_intensity_valid():
    coeff = InterventionCoefficient(
        value=0.05, unit="°C/%", min_intensity=0.0, max_intensity=50.0,
        description="test", assumption="test", limitation="test"
    )
    result = _validate_intensity(25.0, coeff)
    check("validate_intensity 25.0 valid", result == 25.0)
    result = _validate_intensity(0.0, coeff)
    check("validate_intensity 0.0 valid", result == 0.0)
    result = _validate_intensity(50.0, coeff)
    check("validate_intensity 50.0 valid", result == 50.0)


def test_validate_intensity_rejects_none():
    coeff = InterventionCoefficient(0.05, "°C/%", 0.0, 50.0, "test", "test", "test")
    try:
        _validate_intensity(None, coeff)
        check("validate_intensity rejects None", False)
    except ValueError as e:
        check("validate_intensity rejects None", "finite number" in str(e))


def test_validate_intensity_rejects_bool():
    coeff = InterventionCoefficient(0.05, "°C/%", 0.0, 50.0, "test", "test", "test")
    try:
        _validate_intensity(True, coeff)
        check("validate_intensity rejects True", False)
    except ValueError as e:
        check("validate_intensity rejects True", "finite number" in str(e))
    try:
        _validate_intensity(False, coeff)
        check("validate_intensity rejects False", False)
    except ValueError as e:
        check("validate_intensity rejects False", "finite number" in str(e))


def test_validate_intensity_rejects_nan_inf():
    coeff = InterventionCoefficient(0.05, "°C/%", 0.0, 50.0, "test", "test", "test")
    try:
        _validate_intensity(float("nan"), coeff)
        check("validate_intensity rejects NaN", False)
    except ValueError as e:
        check("validate_intensity rejects NaN", "finite number" in str(e))
    try:
        _validate_intensity(float("inf"), coeff)
        check("validate_intensity rejects inf", False)
    except ValueError as e:
        check("validate_intensity rejects inf", "finite number" in str(e))
    try:
        _validate_intensity(float("-inf"), coeff)
        check("validate_intensity rejects -inf", False)
    except ValueError as e:
        check("validate_intensity rejects -inf", "finite number" in str(e))


def test_validate_intensity_rejects_out_of_bounds():
    coeff = InterventionCoefficient(0.05, "°C/%", 0.0, 50.0, "test", "test", "test")
    try:
        _validate_intensity(-1.0, coeff)
        check("validate_intensity rejects negative", False)
    except ValueError as e:
        check("validate_intensity rejects negative", "outside bounds" in str(e))
    try:
        _validate_intensity(51.0, coeff)
        check("validate_intensity rejects > max", False)
    except ValueError as e:
        check("validate_intensity rejects > max", "outside bounds" in str(e))


# ========================================================================
# HELPER FUNCTION TESTS
# ========================================================================

def test_get_base_value_mean():
    data = {"mean": 25.5, "unit": "°C"}
    check("get_base_value extracts mean", _get_base_value(data) == 25.5)


def test_get_base_value_value():
    data = {"value": 30.0, "unit": "°C"}
    check("get_base_value extracts value", _get_base_value(data) == 30.0)


def test_get_base_value_mean_priority():
    data = {"mean": 25.0, "value": 30.0, "unit": "°C"}
    check("get_base_value prefers mean", _get_base_value(data) == 25.0)


def test_get_base_value_zero_preserved():
    data = {"mean": 0.0, "unit": "°C"}
    check("get_base_value preserves zero", _get_base_value(data) == 0.0)


def test_get_base_value_none_missing():
    check("get_base_value None on empty", _get_base_value({}) is None)


def test_get_base_value_none_non_finite():
    check("get_base_value None on NaN", _get_base_value({"mean": float("nan")}) is None)
    check("get_base_value None on inf", _get_base_value({"mean": float("inf")}) is None)


def test_get_base_value_none_non_numeric():
    check("get_base_value None on string", _get_base_value({"mean": "invalid"}) is None)


# ========================================================================
# INTERVENTION APPLICATION TESTS
# ========================================================================

def _base_params():
    """Helper to create baseline parameters matching aggregation structure."""
    return {
        "temperature": {"mean": 35.0, "unit": "°C", "count": 10},
        "apparent_temperature": {"mean": 38.0, "unit": "°C", "count": 10},
        "pm25": {"mean": 100.0, "unit": "µg/m³", "count": 10},
        "pm10": {"mean": 150.0, "unit": "µg/m³", "count": 10},
        "no2": {"mean": 80.0, "unit": "µg/m³", "count": 10},
        "co": {"mean": 5.0, "unit": "mg/m³", "count": 10},
        "so2": {"mean": 20.0, "unit": "µg/m³", "count": 10},
        "o3": {"mean": 60.0, "unit": "µg/m³", "count": 10},
        "relative_humidity": {"mean": 70.0, "unit": "%", "count": 10},
        "wind_speed": {"mean": 3.0, "unit": "m/s", "count": 10},
    }


def test_apply_tree_canopy_temperature():
    params = _base_params()
    result = apply_tree_canopy(params, 20.0)  # 20% canopy increase
    check("tree_canopy temp delta -1.0°C", abs(result["temperature"].reduction_fraction - (-1.0)) < 0.001)  # -0.05 * 20
    check("tree_canopy simulated temp 34.0", abs(result["temperature"].simulated_value - 34.0) < 0.001)
    check("tree_canopy apparent temp delta -1.0°C", abs(result["apparent_temperature"].reduction_fraction - (-1.0)) < 0.001)


def test_apply_tree_canopy_pollutants():
    params = _base_params()
    result = apply_tree_canopy(params, 20.0)
    # PM2.5: 0.0025 * 20 = 0.05, cap 0.15 -> 0.05 reduction, 100 * 0.95 = 95
    check("tree_canopy pm25 reduction 0.05", abs(result["pm25"].reduction_fraction - 0.05) < 0.001)
    check("tree_canopy pm25 simulated 95.0", abs(result["pm25"].simulated_value - 95.0) < 0.001)
    # PM10: 0.0035 * 20 = 0.07, cap 0.20 -> 0.07 reduction, 150 * 0.93 = 139.5
    check("tree_canopy pm10 reduction 0.07", abs(result["pm10"].reduction_fraction - 0.07) < 0.001)
    check("tree_canopy pm10 simulated 139.5", abs(result["pm10"].simulated_value - 139.5) < 0.001)
    # NO2: 0.0015 * 20 = 0.03, cap 0.10 -> 0.03 reduction, 80 * 0.97 = 77.6
    check("tree_canopy no2 reduction 0.03", abs(result["no2"].reduction_fraction - 0.03) < 0.001)
    check("tree_canopy no2 simulated 77.6", abs(result["no2"].simulated_value - 77.6) < 0.001)


def test_apply_tree_canopy_caps():
    params = _base_params()
    # 50% intensity: PM2.5 = 0.0025 * 50 = 0.125 (< 0.15 cap), PM10 = 0.0035 * 50 = 0.175 (< 0.20), NO2 = 0.0015 * 50 = 0.075 (< 0.10)
    result = apply_tree_canopy(params, 50.0)
    check("tree_canopy 50% pm25 0.125", abs(result["pm25"].reduction_fraction - 0.125) < 0.001)
    check("tree_canopy 50% pm10 0.175", abs(result["pm10"].reduction_fraction - 0.175) < 0.001)
    check("tree_canopy 50% no2 0.075", abs(result["no2"].reduction_fraction - 0.075) < 0.001)


def test_apply_tree_canopy_validation():
    params = _base_params()
    try:
        apply_tree_canopy(params, -1.0)
        check("tree_canopy rejects negative", False)
    except ValueError:
        check("tree_canopy rejects negative", True)
    try:
        apply_tree_canopy(params, 51.0)  # max is 50
        check("tree_canopy rejects > max", False)
    except ValueError:
        check("tree_canopy rejects > max", True)


def test_apply_cool_pavement():
    params = _base_params()
    result = apply_cool_pavement(params, 40.0)  # 40% coverage
    # -0.025 * 40 = -1.0°C
    check("cool_pavement temp delta -1.0", abs(result["temperature"].reduction_fraction - (-1.0)) < 0.001)
    check("cool_pavement simulated temp 34.0", abs(result["temperature"].simulated_value - 34.0) < 0.001)
    # No pollutant reduction
    check("cool_pavement no pollutants", "pm25" not in result)


def test_apply_cool_pavement_validation():
    params = _base_params()
    try:
        apply_cool_pavement(params, -1.0)
        check("cool_pavement rejects negative", False)
    except ValueError:
        check("cool_pavement rejects negative", True)
    try:
        apply_cool_pavement(params, 101.0)  # max is 100
        check("cool_pavement rejects > max", False)
    except ValueError:
        check("cool_pavement rejects > max", True)


def test_apply_traffic_reduction():
    params = _base_params()
    result = apply_traffic_reduction(params, 20.0)  # 20% traffic reduction
    # Thermal: -0.005 * 20 = -0.1°C
    check("traffic_reduction temp delta -0.1", abs(result["temperature"].reduction_fraction - (-0.1)) < 0.001)
    # Pollutants: reduction = share * (intensity/100)
    # NO2: 0.60 * 0.20 = 0.12, 80 * 0.88 = 70.4
    check("traffic_reduction no2 reduction 0.12", abs(result["no2"].reduction_fraction - 0.12) < 0.001)
    check("traffic_reduction no2 simulated 70.4", abs(result["no2"].simulated_value - 70.4) < 0.001)
    # CO: 0.65 * 0.20 = 0.13, 5 * 0.87 = 4.35
    check("traffic_reduction co reduction 0.13", abs(result["co"].reduction_fraction - 0.13) < 0.001)
    # PM2.5: 0.30 * 0.20 = 0.06, 100 * 0.94 = 94
    check("traffic_reduction pm25 reduction 0.06", abs(result["pm25"].reduction_fraction - 0.06) < 0.001)
    # PM10: 0.25 * 0.20 = 0.05, 150 * 0.95 = 142.5
    check("traffic_reduction pm10 reduction 0.05", abs(result["pm10"].reduction_fraction - 0.05) < 0.001)
    # SO2 and O3 unchanged
    check("traffic_reduction so2 unchanged", result["so2"].reduction_fraction == 0.0)
    check("traffic_reduction o3 unchanged", result["o3"].reduction_fraction == 0.0)


def test_apply_traffic_reduction_validation():
    params = _base_params()
    try:
        apply_traffic_reduction(params, -1.0)
        check("traffic_reduction rejects negative", False)
    except ValueError:
        check("traffic_reduction rejects negative", True)
    try:
        apply_traffic_reduction(params, 81.0)  # max is 80
        check("traffic_reduction rejects > max", False)
    except ValueError:
        check("traffic_reduction rejects > max", True)


# ========================================================================
# STACKING TESTS
# ========================================================================

def test_stack_interventions_additive_thermal():
    params = _base_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 20.0},      # -1.0°C
        {"type": "cool_pavement", "intensity_pct": 40.0},    # -1.0°C
        {"type": "traffic_reduction", "intensity_pct": 20.0}, # -0.1°C
    ]
    result = stack_interventions(params, interventions)
    # Total thermal delta = -2.1°C (no cap exceeded)
    check("stack thermal total -2.1°C", abs(result["temperature"]["mean"] - 32.9) < 0.001)
    check("stack apparent thermal -2.1°C", abs(result["apparent_temperature"]["mean"] - 35.9) < 0.001)


def test_stack_interventions_thermal_cap():
    params = _base_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 50.0},      # -2.5°C
        {"type": "cool_pavement", "intensity_pct": 100.0},   # -2.5°C
        {"type": "traffic_reduction", "intensity_pct": 80.0}, # -0.4°C
    ]
    # Total = -5.4°C, capped at -4.5°C
    result = stack_interventions(params, interventions)
    check("stack thermal capped at -4.5°C", abs(result["temperature"]["mean"] - 30.5) < 0.001)


def test_stack_interventions_multiplicative_pollutants():
    params = _base_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 20.0},      # pm25: 0.05 reduction
        {"type": "traffic_reduction", "intensity_pct": 20.0}, # pm25: 0.06 reduction
    ]
    # Multiplicative: (1-0.05)*(1-0.06) = 0.95*0.94 = 0.893
    # 100 * 0.893 = 89.3
    result = stack_interventions(params, interventions)
    check("stack pm25 multiplicative ~89.3", abs(result["pm25"]["mean"] - 89.3) < 0.01)


def test_stack_interventions_concentration_floor():
    params = _base_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 50.0},      # pm25: 0.125 reduction
        {"type": "traffic_reduction", "intensity_pct": 80.0}, # pm25: 0.30*0.80 = 0.24 reduction
    ]
    # Total reduction = 1 - (1-0.125)*(1-0.24) = 1 - 0.875*0.76 = 1 - 0.665 = 0.335
    # But tree_canopy cap is 0.15, so max from tree is 0.15
    # Actually tree_canopy cap applies per intervention: tree_canopy 50% -> 0.125 (under 0.15 cap)
    # So multiplicative: (1-0.125)*(1-0.24) = 0.875*0.76 = 0.665
    # 100 * 0.665 = 66.5
    result = stack_interventions(params, interventions)
    check("stack pm25 floor >= 0", result["pm25"]["mean"] >= 0.0)


def test_stack_interventions_validation_unknown_type():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "unknown", "intensity_pct": 10.0}])
        check("stack rejects unknown type", False)
    except ValueError as e:
        check("stack rejects unknown type", "Unknown intervention" in str(e))


def test_stack_interventions_validation_missing_intensity():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "tree_canopy"}])
        check("stack rejects missing intensity", False)
    except ValueError as e:
        check("stack rejects missing intensity", "Missing 'intensity_pct'" in str(e))


def test_stack_interventions_validation_non_finite():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "tree_canopy", "intensity_pct": float("nan")}])
        check("stack rejects NaN", False)
    except ValueError as e:
        check("stack rejects NaN", "finite number" in str(e))


def test_stack_interventions_validation_string():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "tree_canopy", "intensity_pct": "20"}])
        check("stack rejects string", False)
    except ValueError as e:
        check("stack rejects string", "finite number" in str(e))


def test_stack_interventions_validation_bool():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "tree_canopy", "intensity_pct": True}])
        check("stack rejects bool", False)
    except ValueError as e:
        check("stack rejects bool", "finite number" in str(e))


def test_stack_interventions_validation_out_of_range():
    params = _base_params()
    try:
        stack_interventions(params, [{"type": "tree_canopy", "intensity_pct": 150.0}])
        check("stack rejects > 100", False)
    except ValueError as e:
        check("stack rejects > 100", "out of range" in str(e))


def test_stack_interventions_missing_params_preserved():
    params = {"temperature": {"mean": 35.0, "unit": "°C"}}
    interventions = [{"type": "tree_canopy", "intensity_pct": 20.0}]
    result = stack_interventions(params, interventions)
    check("stack preserves missing params keys", "temperature" in result)


def test_stack_interventions_returns_dict_same_structure():
    params = _base_params()
    interventions = [{"type": "tree_canopy", "intensity_pct": 20.0}]
    result = stack_interventions(params, interventions)
    check("stack returns dict", isinstance(result, dict))
    check("stack preserves unit", result["temperature"].get("unit") == "°C")


# ========================================================================
# PROVENANCE TESTS
# ========================================================================

def test_extract_provenance_returns_unknown():
    mock_agg = MagicMock()
    mock_agg.data_sources = ["source1", "source2"]
    result = _extract_provenance(mock_agg)
    check("extract_provenance returns UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_empty_sources():
    mock_agg = MagicMock()
    mock_agg.data_sources = []
    result = _extract_provenance(mock_agg)
    check("extract_provenance empty sources UNKNOWN", result == ProvenanceClass.UNKNOWN)


def _make_provenance_agg(data_sources, provider_map):
    """Create a mock CellAggregation with data_sources and source_provider_map."""
    mock_agg = MagicMock()
    mock_agg.data_sources = data_sources
    mock_agg.source_provider_map = provider_map
    return mock_agg


def test_extract_provenance_known_provider_openaq():
    # Known provider lookup: openaq -> VERIFIED_MEASURED
    mock_agg = _make_provenance_agg(["src1"], {"src1": "openaq"})
    result = _extract_provenance(mock_agg)
    check("openaq -> VERIFIED_MEASURED", result == ProvenanceClass.VERIFIED_MEASURED)


def test_extract_provenance_open_meteo():
    # Open-Meteo -> MODELLED_REANALYSIS (never VERIFIED_MEASURED)
    mock_agg = _make_provenance_agg(["src1"], {"src1": "open-meteo"})
    result = _extract_provenance(mock_agg)
    check("open-meteo -> MODELLED_REANALYSIS", result == ProvenanceClass.MODELLED_REANALYSIS)


def test_extract_provenance_overpass():
    # Overpass (geographic context) -> MODELLED_REANALYSIS
    mock_agg = _make_provenance_agg(["src1"], {"src1": "overpass"})
    result = _extract_provenance(mock_agg)
    check("overpass -> MODELLED_REANALYSIS", result == ProvenanceClass.MODELLED_REANALYSIS)


def test_extract_provenance_demo():
    # Demo -> DEMO_SYNTHETIC
    mock_agg = _make_provenance_agg(["src1"], {"src1": "demo"})
    result = _extract_provenance(mock_agg)
    check("demo -> DEMO_SYNTHETIC", result == ProvenanceClass.DEMO_SYNTHETIC)


def test_extract_provenance_citizen():
    # Citizen -> CITIZEN_REPORTED
    mock_agg = _make_provenance_agg(["src1"], {"src1": "citizen"})
    result = _extract_provenance(mock_agg)
    check("citizen -> CITIZEN_REPORTED", result == ProvenanceClass.CITIZEN_REPORTED)


def test_extract_provenance_missing_data_source_record():
    # Source ID not found in source_provider_map -> UNKNOWN
    mock_agg = _make_provenance_agg(["src1"], {})
    result = _extract_provenance(mock_agg)
    check("missing DataSource record -> UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_source_id_not_in_map():
    # data_sources has an ID not present in source_provider_map
    mock_agg = _make_provenance_agg(["src1"], {})
    result = _extract_provenance(mock_agg)
    check("source id not in map -> UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_unknown_provider():
    # Provider not in _PROVIDER_TO_PROVENANCE -> UNKNOWN
    mock_agg = _make_provenance_agg(["src1"], {"src1": "internal"})
    result = _extract_provenance(mock_agg)
    check("unknown provider 'internal' -> UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_mixed_providers():
    # Mixed providers (openaq + open-meteo) -> conservative UNKNOWN
    mock_agg = _make_provenance_agg(["src1", "src2"], {"src1": "openaq", "src2": "open-meteo"})
    result = _extract_provenance(mock_agg)
    check("mixed providers -> UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_same_provider_multiple_sources():
    # Multiple sources all from openaq -> VERIFIED_MEASURED
    mock_agg = _make_provenance_agg(["src1", "src2"], {"src1": "openaq", "src2": "openaq"})
    result = _extract_provenance(mock_agg)
    check("same provider openaq twice -> VERIFIED_MEASURED", result == ProvenanceClass.VERIFIED_MEASURED)


def test_extract_provenance_source_provider_map_none_values():
    # source_provider_map has None for a source (DataSource deleted)
    mock_agg = _make_provenance_agg(["src1"], {"src1": None})
    result = _extract_provenance(mock_agg)
    check("provider None -> UNKNOWN", result == ProvenanceClass.UNKNOWN)


def test_extract_provenance_realistic_cell_agg_openaq():
    """Realistic cell_agg for an OpenAQ-sourced parameter."""
    mock_agg = MagicMock()
    mock_agg.data_sources = ["3f2b1b4a-1111-2222-3333-444455556666"]
    mock_agg.source_provider_map = {
        "3f2b1b4a-1111-2222-3333-444455556666": "openaq"
    }
    result = _extract_provenance(mock_agg)
    check("realistic openaq -> VERIFIED_MEASURED", result == ProvenanceClass.VERIFIED_MEASURED)


# ========================================================================
# COMPONENT READINESS TESTS
# ========================================================================

def _mock_risk_fn(obs, **kwargs):
    if not obs:
        return None
    return {"overall_score": 50.0, "pollutant_scores": {}, "highest_contributor": "pm25"}


def test_assess_component_readiness_no_obs():
    params = {}
    comp, risk = _assess_component_readiness(params, {"pm25"}, _mock_risk_fn, {})
    check("no obs -> risk_valid False", comp.risk_valid is False)
    check("no obs -> provenance UNKNOWN", comp.provenance == ProvenanceClass.UNKNOWN)
    check("no obs -> missing_reason set", comp.missing_reason == "No observations for this component")


def test_assess_component_readiness_risk_none():
    params = {"pm25": {"mean": 100, "unit": "µg/m³", "count": 5, "provenance": ProvenanceClass.UNKNOWN}}
    comp, risk = _assess_component_readiness(params, {"pm25"}, _mock_risk_fn, {})
    check("risk_valid True", comp.risk_valid is True)
    check("provenance UNKNOWN (not verified)", comp.provenance == ProvenanceClass.UNKNOWN)


def test_assess_component_readiness_all_verified():
    params = {
        "pm25": {"mean": 100, "unit": "µg/m³", "count": 5, "provenance": ProvenanceClass.VERIFIED_MEASURED},
        "pm10": {"mean": 150, "unit": "µg/m³", "count": 5, "provenance": ProvenanceClass.VERIFIED_MEASURED},
    }
    comp, risk = _assess_component_readiness(params, {"pm25", "pm10"}, _mock_risk_fn, {})
    check("all verified -> VERIFIED_MEASURED", comp.provenance == ProvenanceClass.VERIFIED_MEASURED)
    check("all verified -> risk_valid True", comp.risk_valid is True)


def test_assess_component_readiness_mixed_provenance():
    params = {
        "pm25": {"mean": 100, "unit": "µg/m³", "count": 5, "provenance": ProvenanceClass.VERIFIED_MEASURED},
        "pm10": {"mean": 150, "unit": "µg/m³", "count": 5, "provenance": ProvenanceClass.MODELLED_REANALYSIS},
    }
    comp, risk = _assess_component_readiness(params, {"pm25", "pm10"}, _mock_risk_fn, {})
    check("mixed provenance -> UNKNOWN", comp.provenance == ProvenanceClass.UNKNOWN)


# ========================================================================
# CLASSIFY CELL READINESS TESTS
# ========================================================================

def test_classify_no_baseline():
    air = ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations")
    heat = ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations")
    state, reason = classify_cell_readiness(air, heat)
    check("no baseline -> NO_BASELINE", state == BaselineReadinessState.NO_BASELINE)
    check("no baseline -> reason set", reason is not None)


def test_classify_partial_air_missing():
    air = ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations")
    heat = ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None)
    state, reason = classify_cell_readiness(air, heat)
    check("air missing -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)


def test_classify_partial_heat_missing():
    air = ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None)
    heat = ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations")
    state, reason = classify_cell_readiness(air, heat)
    check("heat missing -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)


def test_classify_baseline_available():
    air = ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None)
    heat = ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None)
    state, reason = classify_cell_readiness(air, heat)
    check("both verified -> BASELINE_AVAILABLE", state == BaselineReadinessState.BASELINE_AVAILABLE)
    check("baseline available -> no reason", reason is None)


def test_classify_partial_unverified_provenance():
    air = ComponentReadiness(ProvenanceClass.UNKNOWN, True, None)
    heat = ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None)
    state, reason = classify_cell_readiness(air, heat)
    check("unverified air -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)


# ========================================================================
# BASELINE EXTRACTION TESTS
# ========================================================================

def _make_cell_agg(param_name, mean_val):
    mock = MagicMock()
    mock.to_dict.return_value = {"mean": mean_val, "unit": "µg/m³" if param_name != "temperature" else "°C", "count": 5}
    mock.data_sources = []
    return mock


def test_extract_baseline_no_observations():
    mock_agg = {}
    result = extract_baseline_from_aggregations(mock_agg, "8a2a1072b59ffff", 7)
    check("no obs -> NO_BASELINE", result.readiness_state == BaselineReadinessState.NO_BASELINE)
    check("no obs -> empty baseline_params", result.baseline_parameters == {})
    check("no obs -> air_pollution_risk None", result.air_pollution_risk is None)
    check("no obs -> heat_stress_risk None", result.heat_stress_risk is None)
    check("no obs -> compound_stress None", result.compound_stress is None)


def test_extract_baseline_with_observations():
    mock_agg = {
        "8a2a1072b59ffff": {
            "temperature": _make_cell_agg("temperature", 35.0),
            "pm25": _make_cell_agg("pm25", 100.0),
        }
    }
    with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
        result = extract_baseline_from_aggregations(mock_agg, "8a2a1072b59ffff", 7)
    check("with obs -> PARTIAL_BASELINE (unverified)", result.readiness_state == BaselineReadinessState.PARTIAL_BASELINE)
    check("with obs -> baseline_params populated", "temperature" in result.baseline_parameters)
    check("with obs -> provenance UNKNOWN", result.provenance == ProvenanceClass.UNKNOWN)


# ========================================================================
# SNAPSHOT TESTS
# ========================================================================

def test_build_snapshots_structure():
    snapshots = build_snapshots(
        methodology_version=MethodologyVersion.DT_V1_0,
        interventions=[{"type": "tree_canopy", "intensity_pct": 20.0}],
        resolution=7,
        target_h3_cells=["8a2a1072b59ffff"],
        include_neighbours_k=1,
        hours_back=24,
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        baseline_window_end=datetime.now(timezone.utc),
        baseline_window_start=datetime.now(timezone.utc) - timedelta(hours=24),
        run_readiness_state=BaselineReadinessState.BASELINE_AVAILABLE,
    )
    check("build_snapshots returns SimulationSnapshots", isinstance(snapshots, SimulationSnapshots))
    check("snapshots methodology_version", snapshots.methodology_version == "dt-v1.0")
    check("snapshots h3_resolution", snapshots.h3_resolution == 7)
    check("snapshots interventions snapshot", len(snapshots.interventions_snapshot) == 1)
    check("snapshots target_h3_cells tuple", isinstance(snapshots.target_h3_cells, tuple))
    check("snapshots readiness_state", snapshots.readiness_state == "baseline_available")


def test_snapshots_immutability():
    snapshots = build_snapshots(
        methodology_version=MethodologyVersion.DT_V1_0,
        interventions=[{"type": "tree_canopy", "intensity_pct": 20.0}],
        resolution=7,
        target_h3_cells=["8a2a1072b59ffff"],
        include_neighbours_k=1,
        hours_back=24,
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        baseline_window_end=datetime.now(timezone.utc),
        baseline_window_start=datetime.now(timezone.utc) - timedelta(hours=24),
        run_readiness_state=BaselineReadinessState.BASELINE_AVAILABLE,
    )
    # Try to mutate coefficients_snapshot
    try:
        snapshots.coefficients_snapshot["tree_canopy"]["temp_reduction_per_pct"]["value"] = 999
        check("snapshots coefficients immutable", False)
    except Exception:
        check("snapshots coefficients immutable", True)
    # Try to mutate interventions_snapshot
    try:
        snapshots.interventions_snapshot[0]["intensity_pct"] = 999
        check("snapshots interventions immutable", False)
    except Exception:
        check("snapshots interventions immutable", True)
    # Try to mutate target_h3_cells
    try:
        snapshots.target_h3_cells = ("different",)
        check("snapshots target_h3_cells immutable", False)
    except Exception:
        check("snapshots target_h3_cells immutable", True)


def test_deep_freeze_dict():
    d = {"a": 1, "b": {"c": 2}}
    frozen = _deep_freeze(d)
    check("deep_freeze dict -> MappingProxyType", type(frozen).__name__ == "mappingproxy")
    check("deep_freeze nested frozen", type(frozen["b"]).__name__ == "mappingproxy")


def test_deep_freeze_list():
    lst = [1, 2, [3, 4]]
    frozen = _deep_freeze(lst)
    check("deep_freeze list -> tuple", isinstance(frozen, tuple))
    check("deep_freeze nested list -> tuple", isinstance(frozen[2], tuple))


def test_deep_freeze_set():
    s = {1, 2, 3}
    frozen = _deep_freeze(s)
    check("deep_freeze set -> frozenset", isinstance(frozen, frozenset))


def test_deep_freeze_primitives():
    check("deep_freeze int unchanged", _deep_freeze(42) == 42)
    check("deep_freeze str unchanged", _deep_freeze("test") == "test")
    check("deep_freeze float unchanged", _deep_freeze(3.14) == 3.14)


# ========================================================================
# ENGINE HELPER TESTS
# ========================================================================

def test_make_no_baseline_cell():
    cell = _make_no_baseline_cell("8a2a1072b59ffff", 7, "No data")
    check("make_no_baseline_cell readiness NO_BASELINE", cell["readiness_state"] == BaselineReadinessState.NO_BASELINE)
    check("make_no_baseline_cell has missing_reason", cell["missing_reason"] == "No data")
    check("make_no_baseline_cell simulated_params None", cell["simulated_parameters"] is None)


def test_aggregate_readiness_rules():
    check("any BASELINE_AVAILABLE -> BASELINE_AVAILABLE", 
          _aggregate_readiness(BaselineReadinessState.NO_BASELINE, BaselineReadinessState.BASELINE_AVAILABLE) == BaselineReadinessState.BASELINE_AVAILABLE)
    check("current BASELINE_AVAILABLE preserved", 
          _aggregate_readiness(BaselineReadinessState.BASELINE_AVAILABLE, BaselineReadinessState.PARTIAL_BASELINE) == BaselineReadinessState.BASELINE_AVAILABLE)
    check("no BASELINE_AVAILABLE but PARTIAL -> PARTIAL_BASELINE", 
          _aggregate_readiness(BaselineReadinessState.NO_BASELINE, BaselineReadinessState.PARTIAL_BASELINE) == BaselineReadinessState.PARTIAL_BASELINE)
    check("both NO_BASELINE -> NO_BASELINE", 
          _aggregate_readiness(BaselineReadinessState.NO_BASELINE, BaselineReadinessState.NO_BASELINE) == BaselineReadinessState.NO_BASELINE)


def test_classify_data():
    check("BASELINE_AVAILABLE -> verified_measured_valid", _classify_data(BaselineReadinessState.BASELINE_AVAILABLE) == "verified_measured_valid")
    check("PARTIAL_BASELINE -> unverified_or_partial", _classify_data(BaselineReadinessState.PARTIAL_BASELINE) == "unverified_or_partial")
    check("NO_BASELINE -> unavailable_no_baseline", _classify_data(BaselineReadinessState.NO_BASELINE) == "unavailable_no_baseline")


# ========================================================================
# ENGINE INTEGRATION TESTS (with mocks)
# ========================================================================

def _mock_scenario():
    """Create a mock SimulationScenario."""
    mock = MagicMock()
    mock.id = "test-scenario-1"
    mock.h3_resolution = 7
    mock.target_h3_cells = ["8a2a1072b59ffff"]
    mock.include_neighbours_k = 0
    mock.baseline_hours_back = 24
    mock.air_threshold_set = "CPCB"
    mock.air_scoring_method = "linear"
    # Mock interventions
    mock_iv = MagicMock()
    mock_iv.intervention_type.value = "tree_canopy"
    mock_iv.intensity_pct = 20.0
    mock.interventions = [mock_iv]
    return mock


def _mock_agg_single_cell():
    """Create mock aggregate_observations return for one cell."""
    mock_temp = MagicMock()
    mock_temp.to_dict.return_value = {"mean": 35.0, "unit": "°C", "count": 10}
    mock_temp.data_sources = []
    
    mock_pm25 = MagicMock()
    mock_pm25.to_dict.return_value = {"mean": 100.0, "unit": "µg/m³", "count": 10}
    mock_pm25.data_sources = []
    
    mock_apparent = MagicMock()
    mock_apparent.to_dict.return_value = {"mean": 38.0, "unit": "°C", "count": 10}
    mock_apparent.data_sources = []
    
    mock_rh = MagicMock()
    mock_rh.to_dict.return_value = {"mean": 70.0, "unit": "%", "count": 10}
    mock_rh.data_sources = []
    
    mock_ws = MagicMock()
    mock_ws.to_dict.return_value = {"mean": 3.0, "unit": "m/s", "count": 10}
    mock_ws.data_sources = []
    
    return {
        "8a2a1072b59ffff": {
            "temperature": mock_temp,
            "apparent_temperature": mock_apparent,
            "pm25": mock_pm25,
            "relative_humidity": mock_rh,
            "wind_speed": mock_ws,
        }
    }


def test_run_simulation_no_observations():
    """Test run_simulation when no observations exist."""
    mock_session = MagicMock()
    mock_session.get.return_value = _mock_scenario()
    
    with patch("backend.app.services.simulation.engine.aggregate_observations", return_value={}):
        with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
            with patch("backend.app.services.simulation.engine.get_neighbours", return_value=[]):
                result = run_simulation(mock_session, "test-scenario-1")
    
    check("run_simulation no obs -> NO_BASELINE", result["run_readiness_state"] == BaselineReadinessState.NO_BASELINE)
    check("run_simulation no obs -> cell_results length 1", len(result["cell_results"]) == 1)
    check("run_simulation no obs -> cell readiness NO_BASELINE", result["cell_results"][0]["readiness_state"] == BaselineReadinessState.NO_BASELINE)
    check("run_simulation no obs -> simulated_params None", result["cell_results"][0]["simulated_parameters"] is None)
    check("run_simulation no obs -> snapshots exists", result["snapshots"] is not None)


def test_run_simulation_partial_baseline():
    """Test run_simulation with partial baseline (unverified)."""
    mock_session = MagicMock()
    mock_session.get.return_value = _mock_scenario()
    
    with patch("backend.app.services.simulation.engine.aggregate_observations", return_value=_mock_agg_single_cell()):
        with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
            with patch("backend.app.services.simulation.engine.get_neighbours", return_value=[]):
                result = run_simulation(mock_session, "test-scenario-1")
    
    check("run_simulation partial -> PARTIAL_BASELINE", result["run_readiness_state"] == BaselineReadinessState.PARTIAL_BASELINE)
    check("run_simulation partial -> no simulated_params", result["cell_results"][0]["simulated_parameters"] is None)
    check("run_simulation partial -> baseline_risk present", result["cell_results"][0]["baseline_risk"]["air_pollution_risk"] is not None)


def test_run_simulation_baseline_available():
    """Test run_simulation with verified baseline (mock provenance)."""
    mock_session = MagicMock()
    mock_session.get.return_value = _mock_scenario()
    
    # Create agg with verified provenance
    agg = _mock_agg_single_cell()
    # Patch _extract_provenance to return VERIFIED_MEASURED
    with patch("backend.app.services.simulation.engine.aggregate_observations", return_value=agg):
        with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
            with patch("backend.app.services.simulation.engine.get_neighbours", return_value=[]):
                with patch("backend.app.services.simulation.engine._extract_provenance", return_value=ProvenanceClass.VERIFIED_MEASURED):
                    result = run_simulation(mock_session, "test-scenario-1")
    
    check("run_simulation verified -> BASELINE_AVAILABLE", result["run_readiness_state"] == BaselineReadinessState.BASELINE_AVAILABLE)
    check("run_simulation verified -> simulated_params present", result["cell_results"][0]["simulated_parameters"] is not None)
    check("run_simulation verified -> risk_delta present", result["cell_results"][0]["risk_delta"] is not None)
    check("run_simulation verified -> compound_stress baseline present", result["cell_results"][0]["baseline_risk"]["compound_stress"] is not None)


def test_run_simulation_deterministic_ordering():
    """Test that target cells are processed in sorted order."""
    mock_scenario = _mock_scenario()
    mock_scenario.target_h3_cells = ["cell_c", "cell_a", "cell_b"]
    
    mock_session = MagicMock()
    mock_session.get.return_value = mock_scenario
    
    def make_agg(cell):
        mock = MagicMock()
        mock.to_dict.return_value = {"mean": 35.0, "unit": "°C", "count": 10}
        mock.data_sources = []
        return {cell: {"temperature": mock}}
    
    with patch("backend.app.services.simulation.engine.aggregate_observations", side_effect=lambda *a, **k: {c: v for cell in ["cell_a", "cell_b", "cell_c"] for c, v in make_agg(cell).items()}):
        with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
            with patch("backend.app.services.simulation.engine.get_neighbours", return_value=[]):
                with patch("backend.app.services.simulation.engine._extract_provenance", return_value=ProvenanceClass.VERIFIED_MEASURED):
                    result = run_simulation(mock_session, "test-scenario-1")
    
    # Results should be in sorted order: cell_a, cell_b, cell_c
    cell_order = [r["h3_index"] for r in result["cell_results"]]
    check("run_simulation deterministic sorted order", cell_order == ["cell_a", "cell_b", "cell_c"])


def test_run_simulation_aggregate_once():
    """Test that aggregate_observations is called only once per run."""
    mock_session = MagicMock()
    mock_session.get.return_value = _mock_scenario()
    call_count = [0]
    
    def counting_agg(*args, **kwargs):
        call_count[0] += 1
        return _mock_agg_single_cell()
    
    with patch("backend.app.services.simulation.engine.aggregate_observations", side_effect=counting_agg):
        with patch("backend.app.services.simulation.engine.cell_to_latlng", return_value=(12.97, 77.59)):
            with patch("backend.app.services.simulation.engine.get_neighbours", return_value=[]):
                with patch("backend.app.services.simulation.engine._extract_provenance", return_value=ProvenanceClass.VERIFIED_MEASURED):
                    run_simulation(mock_session, "test-scenario-1")
    
    check("aggregate_observations called once", call_count[0] == 1)


def test_run_simulation_scenario_not_found():
    """Test run_simulation with invalid scenario_id."""
    mock_session = MagicMock()
    mock_session.get.return_value = None
    
    try:
        run_simulation(mock_session, "nonexistent")
        check("run_simulation invalid scenario raises", False)
    except ValueError as e:
        check("run_simulation invalid scenario raises ValueError", "not found" in str(e).lower())


# ========================================================================
# MAIN
# ========================================================================

def main():
    print("=" * 60)
    print("PHASE 6.3 SIMULATION ENGINE TESTS")
    print("=" * 60)
    
    # Methodology registry
    print("\n--- Methodology Registry ---")
    test_methodology_version_exists()
    test_methodology_registry_returns_config()
    test_methodology_coefficients_structure()
    test_methodology_caps()
    test_methodology_thermal_cap()
    test_methodology_immutability()
    test_list_methodologies()
    
    # Intervention validation
    print("\n--- Intervention Validation ---")
    test_validate_intensity_valid()
    test_validate_intensity_rejects_none()
    test_validate_intensity_rejects_bool()
    test_validate_intensity_rejects_nan_inf()
    test_validate_intensity_rejects_out_of_bounds()
    
    # Helper functions
    print("\n--- Helper Functions ---")
    test_get_base_value_mean()
    test_get_base_value_value()
    test_get_base_value_mean_priority()
    test_get_base_value_zero_preserved()
    test_get_base_value_none_missing()
    test_get_base_value_none_non_finite()
    test_get_base_value_none_non_numeric()
    
    # Intervention application
    print("\n--- Intervention Application ---")
    test_apply_tree_canopy_temperature()
    test_apply_tree_canopy_pollutants()
    test_apply_tree_canopy_caps()
    test_apply_tree_canopy_validation()
    test_apply_cool_pavement()
    test_apply_cool_pavement_validation()
    test_apply_traffic_reduction()
    test_apply_traffic_reduction_validation()
    
    # Stacking
    print("\n--- Stacking ---")
    test_stack_interventions_additive_thermal()
    test_stack_interventions_thermal_cap()
    test_stack_interventions_multiplicative_pollutants()
    test_stack_interventions_concentration_floor()
    test_stack_interventions_validation_unknown_type()
    test_stack_interventions_validation_missing_intensity()
    test_stack_interventions_validation_non_finite()
    test_stack_interventions_validation_string()
    test_stack_interventions_validation_bool()
    test_stack_interventions_validation_out_of_range()
    test_stack_interventions_missing_params_preserved()
    test_stack_interventions_returns_dict_same_structure()
    
    # Provenance
    print("\n--- Provenance ---")
    test_extract_provenance_returns_unknown()
    test_extract_provenance_empty_sources()
    test_extract_provenance_known_provider_openaq()
    test_extract_provenance_open_meteo()
    test_extract_provenance_overpass()
    test_extract_provenance_demo()
    test_extract_provenance_citizen()
    test_extract_provenance_missing_data_source_record()
    test_extract_provenance_source_id_not_in_map()
    test_extract_provenance_unknown_provider()
    test_extract_provenance_mixed_providers()
    test_extract_provenance_same_provider_multiple_sources()
    test_extract_provenance_source_provider_map_none_values()
    test_extract_provenance_realistic_cell_agg_openaq()
    
    # Component readiness
    print("\n--- Component Readiness ---")
    test_assess_component_readiness_no_obs()
    test_assess_component_readiness_risk_none()
    test_assess_component_readiness_all_verified()
    test_assess_component_readiness_mixed_provenance()
    
    # Classify readiness
    print("\n--- Classify Readiness ---")
    test_classify_no_baseline()
    test_classify_partial_air_missing()
    test_classify_partial_heat_missing()
    test_classify_baseline_available()
    test_classify_partial_unverified_provenance()
    
    # Baseline extraction
    print("\n--- Baseline Extraction ---")
    test_extract_baseline_no_observations()
    test_extract_baseline_with_observations()
    
    # Snapshots
    print("\n--- Snapshots ---")
    test_build_snapshots_structure()
    test_snapshots_immutability()
    test_deep_freeze_dict()
    test_deep_freeze_list()
    test_deep_freeze_set()
    test_deep_freeze_primitives()
    
    # Engine helpers
    print("\n--- Engine Helpers ---")
    test_make_no_baseline_cell()
    test_aggregate_readiness_rules()
    test_classify_data()
    
    # Engine integration
    print("\n--- Engine Integration (mocked) ---")
    test_run_simulation_no_observations()
    test_run_simulation_partial_baseline()
    test_run_simulation_baseline_available()
    test_run_simulation_deterministic_ordering()
    test_run_simulation_aggregate_once()
    test_run_simulation_scenario_not_found()
    
    print(f"\n{'=' * 60}")
    print(f"RESULTS: {passed} passed, {failed} failed out of {passed + failed}")
    print(f"{'=' * 60}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
