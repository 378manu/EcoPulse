"""Tests for separated General (`rules.py`) and Personal (`personal.py`) Recommendation Engines.

Run with:
    python backend/tests/test_recommendations_split.py
"""

from __future__ import annotations

import os
import sys
import uuid

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import create_app  # noqa: E402
from backend.app.models.user_profile import UserProfile  # noqa: E402
from backend.app.services.recommendations.engine import evaluate_recommendations as engine_eval  # noqa: E402
from backend.app.services.recommendations.personal import evaluate_personal_recommendations  # noqa: E402
from backend.app.services.recommendations.rules import evaluate_recommendations as rules_eval  # noqa: E402
from backend.database import SessionLocal  # noqa: E402

passed = 0
failed = 0


def check(name: str, cond: bool) -> None:
    global passed, failed
    if cond:
        print(f"PASS  {name}")
        passed += 1
    else:
        print(f"FAIL  {name}")
        failed += 1


SAMPLE_CONDITIONS = {
    "metrics": {
        "pm2.5": 42.0,
        "pm10": 60.0,
        "no2": 20.0,
        "temperature": 29.0,
        "apparent_temperature": 30.0,
        "relative_humidity": 55.0,
        "uv_index": 7.0,
        "rainfall": 0.0,
        "wind_speed": 10.0,
    },
    "air_risk_score": 70.0,
    "heat_risk_score": 0.0,
    "csi_score": 35.0,
}


def test_general_engine_unchanged_and_route_parity():
    from_rules = rules_eval(**SAMPLE_CONDITIONS)
    from_engine = engine_eval(**SAMPLE_CONDITIONS)
    check("rules.py matches engine.py identically", from_rules == from_engine)

    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    r_main = client.post("/api/v1/recommendations", json=SAMPLE_CONDITIONS)
    r_eval = client.post("/api/v1/recommendations/evaluate", json=SAMPLE_CONDITIONS)
    check("POST /api/v1/recommendations -> 200", r_main.status_code == 200)
    check("POST /api/v1/recommendations matches /evaluate identically", r_main.json() == r_eval.json())


def test_personal_engine_rules_order_wording_and_rejections():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    general = rules_eval(**SAMPLE_CONDITIONS)
    general_ids = [r["rule_id"] for r in general["recommendations"]]
    general_actions = [r["action"] for r in general["recommendations"]]

    # 1. No profile -> general list unchanged, personalised: false
    resp_none = client.post("/api/v1/recommendations/personal", json=SAMPLE_CONDITIONS)
    check("personal without profile_id -> 200", resp_none.status_code == 200)
    d_none = resp_none.json()["data"]
    check("no profile -> personalised False", d_none["personalised"] is False)
    check("no profile -> same rule_ids", d_none["rules_triggered"] == general_ids)
    check("no profile -> unchanged actions", [r["action"] for r in d_none["recommendations"]] == general_actions)

    # 2. Profile not found -> 404
    resp_404 = client.post(
        "/api/v1/recommendations/personal",
        json={**SAMPLE_CONDITIONS, "profile_id": str(uuid.uuid4())},
    )
    check("personal with unknown profile_id -> 404", resp_404.status_code == 404)

    # 3. Unknown or health-related fields rejected with 422
    for bad_field in (
        {"unknown_key": 1},
        {"health_conditions": ["asthma"]},
        {"symptoms": ["cough"]},
        {"reported_symptoms": ["cough"]},
        {"medications": ["inhaler"]},
        {"environmental_sensitivities": ["dust"]},
        {"age": 30},
        {"age_group": "18_to_34"},
    ):
        resp_422 = client.post(
            "/api/v1/recommendations/personal",
            json={**SAMPLE_CONDITIONS, **bad_field},
        )
        key_name = next(iter(bad_field))
        check(f"reject {key_name} with 422", resp_422.status_code == 422)

    # 4. High activity / over 3 hours + air/heat rule -> moves matching item to top & rewords
    high_res = evaluate_personal_recommendations(
        SAMPLE_CONDITIONS["metrics"],
        air_risk_score=70.0,
        heat_risk_score=0.0,
        csi_score=35.0,
        profile={
            "outdoor_activity_level": "high",
            "outdoor_time_band": "over_3_hours",
            "travel_mode": "cycling",
        },
    )
    check("high/over_3_hours + cycling -> personalised True", high_res["personalised"] is True)
    check("first item is air/heat rule R_ELEVATED_PM25", high_res["recommendations"][0]["rule_id"] == "R_ELEVATED_PM25")
    check("high activity rewording present", "shorter stretches and cooler breaks" in high_res["recommendations"][0]["action"])
    check("cycling rewording present", "quieter route or a later time" in high_res["recommendations"][0]["action"])
    check(
        "every item preserves source_rule_id and general_engine source",
        all(
            r["rule_id"] in general_ids
            and r["source_rule_id"] == r["rule_id"]
            and r["source"] == "general_engine"
            for r in high_res["recommendations"]
        ),
    )
    check("personal engine adds zero new rule_ids", set(high_res["rules_triggered"]) == set(general_ids))

    # 5. Vehicle / public transport reduces outdoor route wording while keeping general precaution
    veh_res = evaluate_personal_recommendations(
        SAMPLE_CONDITIONS["metrics"],
        air_risk_score=70.0,
        heat_risk_score=0.0,
        csi_score=35.0,
        profile={
            "outdoor_activity_level": "moderate",
            "outdoor_time_band": "1_to_3_hours",
            "travel_mode": "vehicle",
        },
    )
    pm_item = [r for r in veh_res["recommendations"] if r["rule_id"] == "R_ELEVATED_PM25"][0]
    check("vehicle reduces roadside walking phrasing", "avoid high-traffic roadsides" not in pm_item["action"] and "vehicle or transit windows closed" in pm_item["action"])

    # 6. Low activity and under 1 hour keeps general wording
    low_res = evaluate_personal_recommendations(
        SAMPLE_CONDITIONS["metrics"],
        air_risk_score=70.0,
        heat_risk_score=0.0,
        csi_score=35.0,
        profile={
            "outdoor_activity_level": "low",
            "outdoor_time_band": "under_1_hour",
            "travel_mode": None,
        },
    )
    check("low activity + under 1h keeps exact general actions", [r["action"] for r in low_res["recommendations"]] == general_actions)

    # 7. Real DB profile lookup via POST /api/v1/recommendations/personal ignores stored health fields
    pid = None
    try:
        prof = client.post(
            "/api/v1/profile",
            json={
                "outdoor_activity_level": "high",
                "travel_mode": "walking",
                "sensitive_data_consent": True,
                "health_conditions": ["sensitive condition xyz"],
                "medications": ["med-abc"],
            },
        )
        check("setup DB profile -> 201", prof.status_code == 201)
        pid = prof.json()["data"]["id"]
        r_pers = client.post(
            "/api/v1/recommendations/personal",
            json={**SAMPLE_CONDITIONS, "profile_id": pid},
        )
        check("POST /recommendations/personal with profile_id -> 200", r_pers.status_code == 200)
        body = r_pers.json()["data"]
        check("DB profile personal response -> personalised True", body["personalised"] is True)
        body_text = str(body).lower()
        check("DB profile sensitive values absent from response", "sensitive condition xyz" not in body_text and "med-abc" not in body_text)
    finally:
        if pid:
            with SessionLocal() as db:
                obj = db.get(UserProfile, uuid.UUID(pid))
                if obj is not None:
                    db.delete(obj)
                db.commit()


def main() -> bool:
    test_general_engine_unchanged_and_route_parity()
    test_personal_engine_rules_order_wording_and_rejections()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
