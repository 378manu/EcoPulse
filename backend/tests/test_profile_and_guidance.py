"""Unit and API tests for Feature 2 (Personal Environmental Profile).

Feature 6 tests will also be added here in Step 3.
Run with:
    python backend/tests/test_profile_and_guidance.py
"""

from __future__ import annotations

import logging
import os
import sys
import uuid
from unittest.mock import patch

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from backend.app.main import create_app  # noqa: E402
from backend.app.models.user_profile import UserProfile  # noqa: E402
from backend.app.services.guidance import GUIDANCE_DISCLAIMER, generate_context_guidance  # noqa: E402
from backend.app.services.recommendations import evaluate_recommendations  # noqa: E402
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


def test_profile_crud_validation_privacy_and_encryption():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    created_ids: list[str] = []

    try:
        # 1. All fields optional -> empty payload succeeds
        resp_empty = client.post("/api/v1/profile", json={})
        check("create empty profile -> 201", resp_empty.status_code == 201)
        empty_id = resp_empty.json()["data"]["id"]
        created_ids.append(empty_id)
        check("empty profile returns valid UUID", bool(uuid.UUID(empty_id)))
        check("no-store Cache-Control header set", "no-store" in resp_empty.headers.get("cache-control", ""))

        # 2. Reject unknown fields
        resp_extra = client.post("/api/v1/profile", json={"unknown_field": "hack"})
        check("unknown field rejected -> 422", resp_extra.status_code == 422)

        # 3. Validate enums
        resp_bad_enum = client.post("/api/v1/profile", json={"outdoor_activity_level": "extreme"})
        check("invalid enum rejected -> 422", resp_bad_enum.status_code == 422)

        # 4. Validate age bounds
        check("negative age rejected -> 422", client.post("/api/v1/profile", json={"age": -1}).status_code == 422)
        check("age > 120 rejected -> 422", client.post("/api/v1/profile", json={"age": 125}).status_code == 422)

        # 5. Reject sensitive fields without consent
        resp_no_consent = client.post(
            "/api/v1/profile",
            json={
                "sensitive_data_consent": False,
                "health_conditions": ["dust sensitivity"],
            },
        )
        check("sensitive fields without consent -> 422", resp_no_consent.status_code == 422)

        # 6. Create with valid preferences + consented sensitive fields
        secret_condition = "seasonal pollen sensitivity"
        secret_med = "daily vitamin supplement"
        resp_full = client.post(
            "/api/v1/profile",
            json={
                "nickname": "Asha",
                "age": 29,
                "age_group": "18_to_34",
                "outdoor_activity_level": "high",
                "outdoor_time_band": "over_3_hours",
                "travel_mode": "cycling",
                "sensitive_data_consent": True,
                "health_conditions": [secret_condition],
                "environmental_sensitivities": ["smoke"],
                "reported_symptoms": ["dry throat"],
                "medications": [secret_med],
            },
        )
        check("create full consented profile -> 201", resp_full.status_code == 201)
        full_data = resp_full.json()["data"]
        pid = full_data["id"]
        created_ids.append(pid)
        check("POST response redacts sensitive fields", full_data["health_conditions"] is None and full_data["has_sensitive_data"] is True)

        # Verify sensitive fields are encrypted at rest in DB (not plaintext)
        with SessionLocal() as db:
            raw_row = db.execute(
                text("SELECT health_conditions, medications FROM user_profiles WHERE id = :pid"),
                {"pid": pid},
            ).fetchone()
            check("DB stores encrypted ciphertext, not plaintext", raw_row is not None and secret_condition not in (raw_row[0] or "") and str(raw_row[0]).startswith("enc:v1:"))

        # 7. GET redacts sensitive fields by default, returns only when explicitly requested
        resp_get_default = client.get(f"/api/v1/profile/{pid}")
        check("GET default -> 200", resp_get_default.status_code == 200)
        d_def = resp_get_default.json()["data"]
        check("GET default omits sensitive fields", d_def["health_conditions"] is None and d_def["medications"] is None)

        resp_get_sens = client.get(f"/api/v1/profile/{pid}?include_sensitive=true")
        d_sens = resp_get_sens.json()["data"]
        check("GET include_sensitive returns decrypted values", d_sens["health_conditions"] == [secret_condition] and d_sens["medications"] == [secret_med])

        # 8. PUT preserves omitted optional fields
        resp_put = client.put(
            f"/api/v1/profile/{pid}",
            json={"travel_mode": "walking"},
        )
        check("PUT partial update -> 200", resp_put.status_code == 200)
        d_put = resp_put.json()["data"]
        check("PUT preserves omitted nickname, age, activity", d_put["nickname"] == "Asha" and d_put["age"] == 29 and d_put["outdoor_activity_level"] == "high" and d_put["travel_mode"] == "walking")
        check("PUT preserves consented sensitive data", d_put["has_sensitive_data"] is True)

        # 9. Verify sensitive values do not appear in logs
        captured_logs: list[str] = []

        class _MemHandler(logging.Handler):
            def emit(self, record):
                captured_logs.append(self.format(record))

        handler = _MemHandler()
        prof_logger = logging.getLogger("backend.app.services.profile_service")
        prof_logger.addHandler(handler)
        prev_level = prof_logger.level
        prof_logger.setLevel(logging.INFO)
        try:
            client.get(f"/api/v1/profile/{pid}?include_sensitive=true")
            client.put(f"/api/v1/profile/{pid}", json={"nickname": "Asha K"})
        finally:
            prof_logger.removeHandler(handler)
            prof_logger.setLevel(prev_level)
        joined_logs = "\n".join(captured_logs)
        check("logs never contain sensitive values or nickname", secret_condition not in joined_logs and secret_med not in joined_logs and "Asha" not in joined_logs)

        # 10. DELETE removes profile permanently and cannot be retrieved
        resp_del = client.delete(f"/api/v1/profile/{pid}")
        check("DELETE profile -> 200", resp_del.status_code == 200)
        created_ids.remove(pid)
        check("deleted profile returns 404 on GET", client.get(f"/api/v1/profile/{pid}").status_code == 404)

    finally:
        with SessionLocal() as db:
            for cid in created_ids:
                obj = db.get(UserProfile, uuid.UUID(cid))
                if obj is not None:
                    db.delete(obj)
            db.commit()


def test_context_aware_guidance_and_safety_boundaries():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    sample_payload = {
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
    base_eval = evaluate_recommendations(
        metrics=sample_payload["metrics"],
        air_risk_score=70.0,
        heat_risk_score=0.0,
        csi_score=35.0,
    )

    # 1. Without profile -> standard recommendations unchanged
    resp_no_profile = client.post("/api/v1/guidance", json=sample_payload)
    check("guidance without profile -> 200", resp_no_profile.status_code == 200)
    d_std = resp_no_profile.json()["data"]
    check("guidance without profile -> tailored False", d_std["tailored"] is False)
    check(
        "guidance without profile preserves exact rule IDs",
        d_std["rules_triggered"] == base_eval["rules_triggered"],
    )
    check(
        "guidance without profile preserves exact standard messages",
        [g["message"] for g in d_std["guidance"]]
        == [r["action"] for r in base_eval["recommendations"]],
    )

    # 2. Unknown profile_id -> 404
    missing_resp = client.post(
        "/api/v1/guidance",
        json={**sample_payload, "profile_id": str(uuid.uuid4())},
    )
    check("guidance with unknown profile_id -> 404", missing_resp.status_code == 404)

    # 3. With high activity + over_3_hours + cycling + consented sensitive health data
    created_id = None
    try:
        prof_resp = client.post(
            "/api/v1/profile",
            json={
                "outdoor_activity_level": "high",
                "outdoor_time_band": "over_3_hours",
                "travel_mode": "cycling",
                "sensitive_data_consent": True,
                "health_conditions": ["mild asthma"],
                "medications": ["rescue inhaler"],
                "reported_symptoms": ["cough"],
            },
        )
        check("setup profile for guidance -> 201", prof_resp.status_code == 201)
        created_id = prof_resp.json()["data"]["id"]

        resp_tailored = client.post(
            "/api/v1/guidance",
            json={**sample_payload, "profile_id": created_id},
        )
        check("guidance with profile -> 200", resp_tailored.status_code == 200)
        d_tail = resp_tailored.json()["data"]
        check("guidance with profile -> tailored True", d_tail["tailored"] is True)
        check("guidance carries required disclaimer", d_tail["disclaimer"] == GUIDANCE_DISCLAIMER)
        check(
            "every guidance item preserves an original rule_id",
            set(d_tail["rules_triggered"]) == set(base_eval["rules_triggered"]),
        )
        check(
            "every guidance item marks source existing_rule",
            all(g["source"] == "existing_rule" for g in d_tail["guidance"]),
        )

        combined_messages = " ".join(g["message"] for g in d_tail["guidance"])
        check("high activity wording tailored", "shorter route or a later time" in combined_messages)
        check("long duration wording tailored", "breaking longer outdoor periods" in combined_messages)
        check("cycling travel mode wording tailored", "alternative cycling routes" in combined_messages)

        # Safety invariants: no diagnosis, no medication advice, no sensitive data leaked
        lowered = combined_messages.lower()
        for forbidden in ("asthma", "diagnos", "inhaler", "medication", "prescrib", "disease", "illness"):
            check(f"guidance excludes forbidden term {forbidden!r}", forbidden not in lowered)

        # Walking + low activity variation check
        p_walk = UserProfile(
            outdoor_activity_level="low",
            outdoor_time_band="under_1_hour",
            travel_mode="walking",
        )
        walk_res = generate_context_guidance(
            sample_payload["metrics"],
            air_risk_score=70.0,
            heat_risk_score=0.0,
            csi_score=35.0,
            profile=p_walk,
        )
        walk_text = " ".join(g["message"] for g in walk_res["guidance"])
        check("low activity wording tailored", "check the latest environmental conditions" in walk_text)
        check("walking travel mode wording tailored", "green-space coverage" in walk_text)

        # Ensure standard risk/CSI untouched
        check(
            "guidance does not modify missing_parameters",
            d_tail["missing_parameters"] == base_eval["missing_parameters"],
        )
    finally:
        if created_id:
            with SessionLocal() as db:
                obj = db.get(UserProfile, uuid.UUID(created_id))
                if obj is not None:
                    db.delete(obj)
                db.commit()


def main() -> bool:
    test_profile_crud_validation_privacy_and_encryption()
    test_context_aware_guidance_and_safety_boundaries()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
