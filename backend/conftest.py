"""Pytest fixtures (used only if pytest is installed)."""

from fastapi.testclient import TestClient  # noqa: F401  (httpx is installed)

from backend.main import app  # noqa: E402


def client():
    return TestClient(app)
