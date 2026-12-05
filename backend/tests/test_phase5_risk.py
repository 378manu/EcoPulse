"""Phase 5 risk services tests (synthetic data, no DB required).

Run with: python backend/tests/test_phase5_risk.py
"""

import os
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from backend.app.services.risk.pollution_risk import (
    calculate_air_pollution_risk,
    calculate_pollutant_score,
    normalize_param,
)
from backend.app.services.risk.heat_stress import calculate_heat_stress_risk
from backend.app.services.risk.compound_stress import calculate_csi, categorize_csi
from backend.app.services.risk.hotspot_detection import detect_hotspots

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


def test_pollutant_score_linear():
    # score = min(100, value/threshold*100)
    s = calculate_pollutant_score(30.0, 60.0)
    check("pollutant score 50% -> 50", abs(s - 50.0) < 0.01)
    s = calculate_pollutant_score(120.0, 60.0)
    check("pollutant score >100 capped", s == 100.0)
    s = calculate_pollutant_score(0.0, 60.0)
    check("pollutant score 0 -> 0", s == 0.0)


def test_normalize_param():
    check("normalize pm2.5", normalize_param("pm2.5") == "pm25")
    check("normalize pm25", normalize_param("pm25") == "pm25")
    check("normalize no2", normalize_param("no2") == "no2")
    check("normalize co", normalize_param("co") == "co")


def test_air_pollution_risk_missing_data():
    obs = {}  # no data at all
    result = calculate_air_pollution_risk(obs)
    check("air risk with no data -> overall None", result["overall_score"] is None)
    check("air risk missing_count = 6", result["missing_count"] == 6)


def test_air_pollution_risk_partial():
    obs = {
        "pm25": {"mean": 120.0, "unit": "µg/m³", "count": 5},
        "pm10": {"mean": 150.0, "unit": "µg/m³", "count": 4},
    }
    result = calculate_air_pollution_risk(obs)
    check("air risk overall is max score", result["overall_score"] is not None)
    # pm25: 120/60 -> min(100, 200) = 100; pm10: 150/100 -> min(100, 150) = 100
    check("air risk max score 100", result["overall_score"] == 100.0)
    check("air risk missing_count 4", result["missing_count"] == 4)
    check("air risk highest is pm25 or pm10", result["highest_contributor"] is not None)


def test_air_pollution_risk_below_threshold():
    obs = {
        "pm25": {"mean": 30.0, "unit": "µg/m³", "count": 5},
    }
    result = calculate_air_pollution_risk(obs)
    # 30/60 = 50
    check("air risk below threshold score 50", abs(result["overall_score"] - 50.0) < 0.01)


def test_air_pollution_risk_no_data_zero_not_fabricated():
    # missing data must not be treated as zero: with no observations,
    # overall must be None (not 0).
    obs = {}
    result = calculate_air_pollution_risk(obs)
    check("no data -> None not 0", result["overall_score"] is None)


def test_heat_stress_risk_full():
    obs = {
        "temperature": {"mean": 38.0, "unit": "°C", "count": 10},
        "relative_humidity": {"mean": 85.0, "unit": "%", "count": 10},
        "apparent_temperature": {"mean": 40.0, "unit": "°C", "count": 9},
        "wind_speed": {"mean": 2.0, "unit": "m/s", "count": 10},
    }
    result = calculate_heat_stress_risk(obs)
    # 3 of 4 params flag stress (temp>35, humidity>80, apparent>35); wind doesn't
    check("heat stress overall 75.0", abs(result["overall_score"] - 75.0) < 0.01)
    check("heat stress has 0 missing params", len(result["missing_params"]) == 0)
    check("heat stress observation_count 39", result["observation_count"] == 39)


def test_heat_stress_risk_too_few_params():
    obs = {
        "temperature": {"mean": 38.0, "unit": "°C", "count": 3},
    }
    result = calculate_heat_stress_risk(obs)
    # only 1 valid param < MIN_VALID_HEAT_PARAMS (3) -> None
    check("heat stress with 1 param -> None", result["overall_score"] is None)
    check("heat stress missing params listed", "relative_humidity" in result["missing_params"])


def test_heat_stress_missing_not_zero():
    # missing humidity must not count as zero -> only 2 valid params -> None
    obs = {
        "temperature": {"mean": 38.0, "unit": "°C", "count": 3},
        "apparent_temperature": {"mean": 40.0, "unit": "°C", "count": 2},
    }
    result = calculate_heat_stress_risk(obs)
    check("heat stress 2 valid params -> None", result["overall_score"] is None)


def test_csi_both_valid():
    air = calculate_air_pollution_risk({
        "pm25": {"mean": 120.0, "unit": "µg/m³", "count": 5},
    })
    heat = calculate_heat_stress_risk({
        "temperature": {"mean": 38.0, "unit": "°C", "count": 5},
        "relative_humidity": {"mean": 85.0, "unit": "%", "count": 5},
        "apparent_temperature": {"mean": 40.0, "unit": "°C", "count": 5},
    })
    csi = calculate_csi(air, heat)
    check("csi valid True", csi["valid"] is True)
    check("csi = 0.5*air + 0.5*heat", abs(csi["csi"] - (0.5 * air["overall_score"] + 0.5 * heat["overall_score"])) < 0.01)


def test_csi_missing_component_invalid():
    air = calculate_air_pollution_risk({
        "pm25": {"mean": 120.0, "unit": "µg/m³", "count": 5},
    })
    heat = calculate_heat_stress_risk({
        "temperature": {"mean": 38.0, "unit": "°C", "count": 5},
    })  # only 1 param -> invalid
    csi = calculate_csi(air, heat)
    check("csi invalid when heat missing", csi["valid"] is False)
    check("csi None when components missing", csi["csi"] is None)


def test_csi_categories():
    check("categorize_csi 0 -> Low", categorize_csi(0.0) == "Low")
    check("categorize_csi 20 -> Low", categorize_csi(20.0) == "Low")
    check("categorize_csi 25 -> Moderate", categorize_csi(25.0) == "Moderate")
    check("categorize_csi 40 -> Moderate", categorize_csi(40.0) == "Moderate")
    check("categorize_csi 50 -> Elevated", categorize_csi(50.0) == "Elevated")
    check("categorize_csi 60 -> Elevated", categorize_csi(60.0) == "Elevated")
    check("categorize_csi 80 -> High", categorize_csi(80.0) == "High")
    check("categorize_csi 90 -> Very High", categorize_csi(90.0) == "Very High")
    check("categorize_csi 100 -> Very High", categorize_csi(100.0) == "Very High")
    check("categorize_csi None -> N/A", categorize_csi(None) == "N/A")


def make_air_result(score):
    return {
        "overall_score": score,
        "per_parameter": {},
        "highest_contributor": "pm25",
        "missing_count": 0,
        "observation_count": 10,
        "methodology": "test",
    }


def make_heat_result(score):
    return {
        "overall_score": score,
        "per_parameter": {},
        "missing_params": [],
        "observation_count": 10,
        "valid_param_count": 3,
        "methodology": "test",
    }


def test_hotspot_detection_threshold():
    cells = {
        "cellA": {
            "air_pollution_risk": make_air_result(75.0),
            "heat_stress_risk": make_heat_result(80.0),
            "compound_stress": None,
        }
    }
    result = detect_hotspots(cells)
    check("hotspot detected for cellA", len(result["hotspots"]) >= 1)
    metrics = [h["metric"] for h in result["hotspots"]]
    check("metrics include air and heat", "air_pollution" in metrics and "heat_stress" in metrics)


def test_hotspot_below_threshold_not_hotspot():
    cells = {
        "cellA": {
            "air_pollution_risk": make_air_result(30.0),
            "heat_stress_risk": make_heat_result(20.0),
            "compound_stress": None,
        }
    }
    result = detect_hotspots(cells)
    check("no hotspots below threshold", len(result["hotspots"]) == 0)


def test_hotspot_insufficient_observations():
    cells = {
        "cellA": {
            "air_pollution_risk": {"overall_score": 90.0, "observation_count": 0},
            "heat_stress_risk": None,
            "compound_stress": None,
        }
    }
    # observation_count is 0 -> should be excluded
    result = detect_hotspots(cells, min_observations=5)
    check("cell with 0 obs excluded", len(result["excluded"]) == 1)


def test_hotspot_freshness():
    air = make_air_result(90.0)
    air["observation_count"] = 10
    air["newest_ts"] = "2099-01-01T00:00:00"  # far future -> fresh
    heat = make_heat_result(80.0)
    heat["observation_count"] = 10
    heat["newest_ts"] = "2000-01-01T00:00:00"  # old -> stale
    cells = {
        "cellA": {
            "air_pollution_risk": air,
            "heat_stress_risk": heat,
            "compound_stress": None,
        }
    }
    result = detect_hotspots(cells)
    check("stale heat data -> cell excluded", len(result["excluded"]) == 1)


def main():
    test_pollutant_score_linear()
    test_normalize_param()
    test_air_pollution_risk_missing_data()
    test_air_pollution_risk_partial()
    test_air_pollution_risk_below_threshold()
    test_air_pollution_risk_no_data_zero_not_fabricated()
    test_heat_stress_risk_full()
    test_heat_stress_risk_too_few_params()
    test_heat_stress_missing_not_zero()
    test_csi_both_valid()
    test_csi_missing_component_invalid()
    test_csi_categories()
    test_hotspot_detection_threshold()
    test_hotspot_below_threshold_not_hotspot()
    test_hotspot_insufficient_observations()
    test_hotspot_freshness()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)