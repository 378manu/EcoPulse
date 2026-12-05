"""Unit and API tests for Feature 5 (AI Explanation Layer & Numeric Validation).

Run with:
    python backend/tests/test_ai_explanation.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import httpx

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient  # noqa: E402

from backend.config import ENV_FILE, load_settings  # noqa: E402
from backend.app.main import create_app, log_gemini_startup_status  # noqa: E402
from backend.app.services.ai import (  # noqa: E402
    REQUIRED_ENDING,
    extract_allowed_numbers,
    validate_explanation,
)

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


SAMPLE_INPUT = {
    "latitude": 12.9716,
    "longitude": 77.5946,
    "h3_index": "87618924dffffff",
    "weather": {
        "temperature": {"value": 33.5, "unit": "°C", "source": "open-meteo", "measurement_type": "MODELLED"},
        "relative_humidity": {"value": 64.0, "unit": "%", "source": "open-meteo", "measurement_type": "MODELLED"},
    },
    "air_quality": {
        "pm2.5": {"value": 42.0, "unit": "µg/m³", "source": "open-meteo-air-quality", "measurement_type": "MODELLED"},
    },
    "air_pollution_risk": {"overall_score": 70.0},
    "heat_stress_risk": {"overall_score": 25.0},
    "compound_stress": {
        "csi": 47.5,
        "category": "Elevated",
        "methodology_version": "csi-prototype-v1",
    },
    "data_status": "available",
    "sources": ["open-meteo", "open-meteo-air-quality"],
    "timestamp": "2026-12-05T06:30:00+00:00",
}


def test_validator_accepts_faithful_explanation():
    nums = extract_allowed_numbers(SAMPLE_INPUT)
    check("extract_allowed_numbers includes 33.5 and 47.5", 33.5 in nums and 47.5 in nums)

    good_text = (
        "At coordinates 12.9716, 77.5946 (updated 2026-12-05T06:30:00+00:00), "
        "modelled temperature is 33.5 °C with relative humidity at 64%. "
        "Model-based PM2.5 is 42 µg/m³, giving an air pollution risk score of 70 "
        "and a heat stress risk score of 25. The prototype Combined Stress Index "
        "(csi-prototype-v1) is 47.5 (Elevated). "
        + REQUIRED_ENDING
    )
    ok, reason = validate_explanation(good_text, SAMPLE_INPUT)
    check("validator accepts faithful text with chemical names", ok and reason is None)


def test_validator_rejects_hallucinated_numbers():
    hallucinated = (
        "Temperature is 33.5 °C and AQI is 145, while PM2.5 is 42 µg/m³. "
        + REQUIRED_ENDING
    )
    ok, reason = validate_explanation(hallucinated, SAMPLE_INPUT)
    check("validator rejects hallucinated number 145", not ok and "145" in (reason or ""))

    date_collision = (
        "Temperature is 33.5 °C and PM10 is 5 µg/m³. "
        + REQUIRED_ENDING
    )
    ok2, reason2 = validate_explanation(date_collision, SAMPLE_INPUT)
    check("validator rejects 5 even though day-of-month in timestamp is 05", not ok2 and "5" in (reason2 or ""))


def test_validator_rejects_missing_disclaimer_and_medical_claims():
    no_ending = "Temperature is 33.5 °C and CSI is 47.5."
    ok, _ = validate_explanation(no_ending, SAMPLE_INPUT)
    check("validator rejects missing required ending", not ok)

    medical = "Temperature is 33.5 °C. We diagnose heat stroke. " + REQUIRED_ENDING
    ok_med, _ = validate_explanation(medical, SAMPLE_INPUT)
    check("validator rejects diagnostic phrasing", not ok_med)


def test_explain_endpoint_handles_missing_key_and_llm_responses():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)

    # 1. Missing API key -> graceful unavailable response with structured_data
    with patch("backend.app.services.ai.explainer.settings.gemini_api_key", None), patch.dict(
        os.environ, {}, clear=False
    ):
        os.environ.pop("GEMINI_API_KEY", None)
        resp = client.post("/api/v1/environmental-risk/explain", json=SAMPLE_INPUT)

    check("explain without API key -> 200", resp.status_code == 200)
    data = resp.json()["data"]
    check("explain without key -> ai_available False", data["ai_available"] is False)
    check("explain without key -> structured_data preserved", data["structured_data"]["compound_stress"]["csi"] == 47.5)

    # 2. Mocked Gemini returning valid text
    valid_reply = (
        "Modelled temperature is 33.5 °C, humidity is 64%, and model-based PM2.5 is 42 µg/m³. "
        "Air risk is 70, heat risk is 25, and the prototype CSI (csi-prototype-v1) is 47.5. "
        + REQUIRED_ENDING
    )

    async def fake_gemini_valid(api_key, model, structured):
        return valid_reply

    with patch("backend.app.services.ai.explainer.settings.gemini_api_key", "test-key"), patch(
        "backend.app.services.ai.explainer._call_gemini", fake_gemini_valid
    ):
        resp_ok = client.post("/api/v1/environmental-risk/explain", json=SAMPLE_INPUT)

    check("explain mocked valid -> 200", resp_ok.status_code == 200)
    d_ok = resp_ok.json()["data"]
    check("explain mocked valid -> ai_available True", d_ok["ai_available"] is True)
    check("explain mocked valid -> validation_passed True", d_ok["validation_passed"] is True)
    check("explain mocked valid -> ends with disclaimer", d_ok["explanation"].endswith(REQUIRED_ENDING))

    # 3. Mocked Gemini hallucinating a number -> rejected
    async def fake_gemini_bad(api_key, model, structured):
        return "Air pollution risk is 99 today. " + REQUIRED_ENDING

    with patch("backend.app.services.ai.explainer.settings.gemini_api_key", "test-key"), patch(
        "backend.app.services.ai.explainer._call_gemini", fake_gemini_bad
    ):
        resp_bad = client.post("/api/v1/environmental-risk/explain", json=SAMPLE_INPUT)

    d_bad = resp_bad.json()["data"]
    check("explain mocked hallucination -> rejected", d_bad["ai_available"] is False and d_bad["validation_passed"] is False)
    check("explain rejected still returns structured_data", d_bad["structured_data"]["compound_stress"]["csi"] == 47.5)

    # 4. Swagger docs
    openapi = client.get("/openapi.json")
    check("openapi includes /api/v1/environmental-risk/explain", "/api/v1/environmental-risk/explain" in openapi.json()["paths"])


def test_config_loads_gemini_key_from_env_file_regardless_of_cwd():
    check("ENV_FILE resolves to backend/.env", ENV_FILE == Path(repo_root) / "backend" / ".env")
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_env = Path(tmp_dir) / ".env"
        tmp_env.write_text(
            "DATABASE_URL=postgresql+psycopg://postgres:test@localhost:5432/test_db\n"
            "GEMINI_API_KEY=dummy-test-key-from-env\n",
            encoding="utf-8",
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_dir)
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("GEMINI_API_KEY", None)
                loaded = load_settings(env_file=tmp_env)
        finally:
            os.chdir(old_cwd)
    check("load_settings reads GEMINI_API_KEY from explicit .env path", loaded.gemini_api_key == "dummy-test-key-from-env")


def test_explain_error_categorization_and_no_secret_leak():
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    fake_secret = "SECRET-DO-NOT-LEAK-KEY"

    class _FakeResp:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

    class _FakeAsyncClient:
        def __init__(self, response=None, exc=None):
            self._response = response
            self._exc = exc

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            if self._exc is not None:
                raise self._exc
            return self._response

    cases = [
        ("auth error", _FakeResp(401, {"error": {"message": "API key not valid"}}), None),
        ("quota error", _FakeResp(429, {"error": {"message": "Quota exceeded"}}), None),
        ("network error", None, httpx.ConnectError(f"Failed calling ?key={fake_secret}")),
    ]
    for expected_cat, fake_resp, fake_exc in cases:
        with patch("backend.app.services.ai.explainer.settings.gemini_api_key", fake_secret), patch(
            "backend.app.services.ai.explainer.httpx.AsyncClient",
            return_value=_FakeAsyncClient(response=fake_resp, exc=fake_exc),
        ):
            resp = client.post("/api/v1/environmental-risk/explain", json=SAMPLE_INPUT)
        body = resp.json()["data"]
        check(f"{expected_cat} -> ai_available False", body["ai_available"] is False)
        check(f"{expected_cat} -> error_category matches", body["error_category"] == expected_cat)
        check(f"{expected_cat} -> no API key leaked", fake_secret not in str(body))

    with patch("backend.app.main.settings.gemini_api_key", None), patch.dict(os.environ, {}, clear=False):
        os.environ.pop("GEMINI_API_KEY", None)
        check("startup status reports missing", log_gemini_startup_status() == "Gemini key: missing")
    with patch("backend.app.main.settings.gemini_api_key", "dummy"):
        check("startup status reports loaded", log_gemini_startup_status() == "Gemini key: loaded")


def main() -> bool:
    test_validator_accepts_faithful_explanation()
    test_validator_rejects_hallucinated_numbers()
    test_validator_rejects_missing_disclaimer_and_medical_claims()
    test_explain_endpoint_handles_missing_key_and_llm_responses()
    test_config_loads_gemini_key_from_env_file_regardless_of_cwd()
    test_explain_error_categorization_and_no_secret_leak()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
