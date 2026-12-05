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


def main() -> bool:
    test_profile_crud_validation_privacy_and_encryption()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
