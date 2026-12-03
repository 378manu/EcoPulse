"""EcoPulse backend tests.

Run with either:
    python backend/tests/test_backend.py
    python -m pytest backend/tests

Uses FastAPI's TestClient (httpx is installed) so the real HTTP surface,
status codes and CORS headers are exercised.
"""

import os
import sys

# Ensure the repository root (which contains the ``backend`` package) is importable.
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi import HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.config import settings  # noqa: E402
from backend.database import engine  # noqa: E402
from backend.main import _check_database, app  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)


def test_app_imports():
    assert app is not None
    assert app.title == "EcoPulse API"
    assert app.version == "1.0.0"


def test_database_module_imports_without_connecting():
    # Importing the database module must not require a live PostgreSQL server.
    assert engine is not None


def test_root_endpoint():
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "Running"
    assert "EcoPulse" in body["message"]


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "healthy"}


def test_database_health_endpoint_responds():
    """/health/database responds whether database is up or down."""
    resp = client.get("/health/database")
    assert resp.status_code in (200, 503)
    body = resp.json()
    # Legacy root endpoint returns plain dict, not envelope
    if resp.status_code == 200:
        assert "status" in body
    else:
        assert "ok" in body


def test_api_v1_health_endpoint():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["data"]["status"] == "healthy"


def test_api_v1_database_health():
    """Test /api/v1/health/database responds correctly."""
    resp = client.get("/api/v1/health/database")
    assert resp.status_code in (200, 503)
    body = resp.json()
    assert "ok" in body


def test_openapi_documents_versioned_routes():
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json()["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/health/database" in paths


def test_docs_available():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_cors_preflight_allows_frontend_origin():
    resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_config_loads():
    assert settings.database_url
    assert settings.environment in {"development", "production"}
    assert settings.api_v1_prefix == "/api/v1"
    assert "http://localhost:5173" in settings.cors_origins
    assert "http://127.0.0.1:5173" in settings.cors_origins


def test_database_health_check_function():
    """Test the _check_database() service layer works correctly."""
    result = _check_database()
    assert isinstance(result, tuple)
    assert len(result) == 2
    ok, database_status = result
    assert isinstance(ok, bool)
    assert isinstance(database_status, str)


def test_no_secrets_in_api_responses():
    # The password from backend/.env must never appear in any response body.
    forbidden = ("zoro", "CHANGE_ME", "postgresql+psycopg://")
    for path in ["/", "/health", "/health/database", "/api/v1/health", "/api/v1/health/database"]:
        text = client.get(path).text
        for token in forbidden:
            assert token not in text, f"secret token {token!r} leaked at {path}"


def test_http_exception_handler_envelope():
    """The API exception handler must always return an envelope.
    Use the v1 endpoint which returns the envelope format.
    """
    body = client.get("/api/v1/health/database").json()
    assert "ok" in body
    assert "data" in body or body.get("ok") is False
    assert "error" in body or body.get("ok") is True
    if body.get("ok") is True:
        assert "status" in str(body.get("data", "")).lower()


def test_env_does_not_expose_credentials():
    resp = client.get("/api/v1/health")
    assert "zoro" not in resp.text


def run_all():
    tests = [
        fn
        for name, fn in sorted(globals().items())
        if name.startswith("test_") and callable(fn)
    ]
    passed = 0
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"PASS  {fn.__name__}")
            passed += 1
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL  {fn.__name__}: {exc}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed out of {len(tests)}")
    return failed == 0


if __name__ == "__main__":
    ok = run_all()
    sys.exit(0 if ok else 1)