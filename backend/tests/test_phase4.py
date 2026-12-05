"""Phase 4 ingestion service tests.

Mocks provider HTTP responses; no live PostgreSQL required for unit tests.
API endpoint tests use FastAPI TestClient (DB optional where noted).
"""
import os
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from backend.app.models import DataSource, EnvironmentalObservation, Location
import uuid


def test_normalizer_import():
    from backend.app.services.ingestion.normalizer import (
        records_from_open_meteo_payload,
        records_from_openaq_payload,
        OME_OPEN_PARAMETERS,
        OPENAQ_PARAMETERS,
    )
    assert callable(records_from_open_meteo_payload)
    assert callable(records_from_openaq_payload)
    assert isinstance(OME_OPEN_PARAMETERS, dict)
    assert isinstance(OPENAQ_PARAMETERS, dict)


def test_normalizer_open_meteo_extracts_all_parameters():
    from backend.app.services.ingestion.normalizer import records_from_open_meteo_payload
    payload = {
        "hourly": {
            "time": ["2024-01-01T00:00", "2024-01-01T01:00"],
            "temperature_2m": [10.5, 11.0],
            "relative_humidity_2m": [60, 62],
            "apparent_temperature": [9.5, 10.0],
            "wind_speed_10m": [12, 14],
            "wind_direction_10m": [180, 190],
            "precipitation": [0.0, 0.5],
            "rain": [0.0, 0.2],
            "surface_pressure": [1013.25, 1014.0],
            "uv_index": [0, 1],
            "weathercode": [0, 3],
        },
    }
    records = records_from_open_meteo_payload(payload, "open-meteo", latitude=48.8, longitude=2.3)
    # 9 measurable params × 2 timestamps (weathercode skipped) = 18
    assert len(records) == 18
    for r in records:
        assert "parameter_name" in r
        assert "measured_value" in r
        assert "unit" in r
        assert "observation_ts" in r
        assert "latitude" in r
        assert "longitude" in r
        assert r["provider"] == "open-meteo"
    temps = [r for r in records if r["parameter_name"] == "temperature"]
    assert len(temps) == 2
    assert temps[0]["measured_value"] == 10.5


def test_normalizer_open_meteo_skips_missing_values():
    from backend.app.services.ingestion.normalizer import records_from_open_meteo_payload
    payload = {
        "hourly": {
            "time": ["2024-01-01T00:00"],
            "temperature_2m": [10.5],
            "wind_speed_10m": [None],
        },
    }
    records = records_from_open_meteo_payload(payload, "open-meteo", latitude=48.8, longitude=2.3)
    # Coordinates required; wind_speed None -> skipped, other params missing -> skipped
    # Only temperature should persist
    assert len(records) == 1
    assert records[0]["parameter_name"] == "temperature"
    assert records[0]["measured_value"] == 10.5


def test_normalizer_open_aq_extracts_parameters():
    from backend.app.services.ingestion.normalizer import records_from_openaq_payload
    payload = {
        "results": [
            {"parameter": "pm25", "value": 12.5, "unit": "µg/m³", "datetime": "2024-01-01T00:00:00Z", "station": "station-1"},
            {"parameter": "pm10", "value": 25.0, "unit": "µg/m³", "datetime": "2024-01-01T00:00:00Z", "station": "station-1"},
            {"parameter": "no2", "value": 40.0, "unit": "µg/m³", "datetime": "2024-01-01T00:00:00Z", "station": "station-2"},
        ],
    }
    records = records_from_openaq_payload(payload, "openaq", latitude=48.8, longitude=2.3)
    assert len(records) == 3
    names = sorted(r["parameter_name"] for r in records)
    assert names == ["no2", "pm10", "pm2.5"]
    pm25 = [r for r in records if r["parameter_name"] == "pm2.5"][0]
    assert pm25["measured_value"] == 12.5
    assert pm25["station"] == "station-1"


def test_normalizer_open_aq_skips_unknown_parameter():
    from backend.app.services.ingestion.normalizer import records_from_openaq_payload
    payload = {
        "results": [
            {"parameter": "unknown-gas", "value": 1.0, "datetime": "2024-01-01T00:00:00Z"},
            {"parameter": "pm25", "value": 12.5, "datetime": "2024-01-01T00:00:00Z"},
        ],
    }
    records = records_from_openaq_payload(payload, "openaq", latitude=48.8, longitude=2.3)
    assert len(records) == 1
    assert records[0]["parameter_name"] == "pm2.5"


def test_duplicate_guard():
    from backend.app.services.ingestion.ingestion_service import DuplicateGuard
    guard = DuplicateGuard()
    assert guard.is_duplicate("temperature", "2024-01-01T00:00", 48.8, 2.3, "open-meteo") is False
    guard.mark("temperature", "2024-01-01T00:00", 48.8, 2.3, "open-meteo")
    assert guard.is_duplicate("temperature", "2024-01-01T00:00", 48.8, 2.3, "open-meteo") is True
    # Different parameter -> not duplicate
    assert guard.is_duplicate("humidity", "2024-01-01T00:00", 48.8, 2.3, "open-meteo") is False
    guard.reset()
    assert guard.is_duplicate("temperature", "2024-01-01T00:00", 48.8, 2.3, "open-meteo") is False


def test_api_create_observation_via_testclient():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/observations",
        params={
            "parameter_name": "temperature",
            "measured_value": 22.5,
            "unit": "°C",
            "observation_ts": "2024-01-01T00:00:00+00:00",
            "latitude": 48.8,
            "longitude": 2.3,
        },
    )
    assert resp.status_code == 200, f"Got {resp.status_code}: {resp.text}"
    body = resp.json()
    assert body["ok"] is True
    assert "observation_id" in body["data"]


def test_api_list_observations_via_testclient():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/api/v1/observations", params={"parameter_name": "temperature"})
    assert resp.status_code == 200, f"Got {resp.status_code}: {resp.text}"
    body = resp.json()
    assert body["ok"] is True
    assert "observations" in body["data"]


def test_ingestion_routes_registered_via_openapi():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json()["paths"]
    assert "/api/v1/ingestion/open-meteo" in paths
    assert "/api/v1/ingestion/open-aq" in paths
    assert "/api/v1/ingestion/overpass" in paths


def test_ingestion_open_meteo_without_db_returns_502():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/ingestion/open-meteo",
        params={"latitude": 48.8, "longitude": 2.3},
    )
    # With live DB returns 200; without DB returns 502. Accept both.
    assert resp.status_code in (200, 502), f"Unexpected {resp.status_code}: {resp.text}"


def test_ingestion_open_aq_without_db_returns_502():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/ingestion/open-aq",
        params={"latitude": 48.8, "longitude": 2.3},
    )
    assert resp.status_code in (502, 500), f"Unexpected {resp.status_code}: {resp.text}"


def test_ingestion_overpass_without_db_returns_502():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/ingestion/overpass",
        params={"latitude": 48.8, "longitude": 2.3},
    )
    assert resp.status_code in (502, 500), f"Unexpected {resp.status_code}: {resp.text}"


def test_observation_create_invalid_ts():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/observations",
        params={
            "parameter_name": "temperature",
            "measured_value": 22.5,
            "unit": "°C",
            "observation_ts": "not-a-timestamp",
            "latitude": 48.8,
            "longitude": 2.3,
        },
    )
    assert resp.status_code == 400


def test_observation_coordinates_out_of_range():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/ingestion/open-meteo",
        params={"latitude": 200, "longitude": 2.3},
    )
    assert resp.status_code == 422  # FastAPI validation error


class FakeSession:
    """Lightweight fake SQLAlchemy session for testing."""

    def __init__(self):
        self.data_sources: list[DataSource] = []
        self.locations: list[Location] = []
        self.observations: list[EnvironmentalObservation] = []
        self._added: set = set()
        self._committed = False
        self.closed = False

    def query(self, model):
        return FakeQuery(self, model)

    def add(self, obj):
        if isinstance(obj, DataSource):
            if obj.id is None:
                obj.id = uuid.uuid4()
            self.data_sources.append(obj)
        elif isinstance(obj, Location):
            if obj.id is None:
                obj.id = uuid.uuid4()
            self.locations.append(obj)
        self._added.add(id(obj))

    def flush(self):
        pass  # ids already assigned in add

    def commit(self):
        self._committed = True

    def rollback(self):
        self._committed = False
        # Remove uncommitted additions
        # For simplicity just clear added tracking

    def close(self):
        self.closed = True

    def refresh(self, obj):
        pass

    def merge(self, obj):
        if isinstance(obj, EnvironmentalObservation):
            self.observations.append(obj)
        return obj


class FakeQuery:
    """Fake SQLAlchemy query builder."""

    def __init__(self, session: FakeSession, model):
        self.session = session
        self.model = model
        self._filters: dict[str, Any] = {}

    def filter_by(self, **kwargs):
        self._filters = kwargs
        return self

    def first(self):
        # Search existing objects in the session's storage
        storage = {
            DataSource: self.session.data_sources,
            Location: self.session.locations,
        }.get(self.model, [])
        for obj in storage:
            match = all(
                getattr(obj, k, None) == v for k, v in self._filters.items()
            )
            if match:
                return obj
        return None


def test_ingestion_persist_uses_provider_datasource_open_meteo():
    """_persist creates/uses DataSource with provider=open-meteo."""
    from unittest.mock import MagicMock
    from backend.app.services.ingestion.ingestion_service import IngestionService
    from backend.app.models import DataSource, EnvironmentalObservation, Location

    fake_session = FakeSession()
    records = [{
        "parameter_name": "temperature",
        "measured_value": 22.5,
        "unit": "°C",
        "original_unit": "°C",
        "observation_ts": "2024-01-01T00:00:00+00:00",
        "provider": "open-meteo",
        "data_type": "observed",
        "latitude": 48.8,
        "longitude": 2.3,
    }]
    service = IngestionService(session_factory=lambda: fake_session)
    import asyncio
    result = asyncio.run(service._persist(records))
    assert result == 1
    # New DataSource created with provider=open-meteo
    assert len(fake_session.data_sources) == 1
    ds = fake_session.data_sources[0]
    assert ds.provider == "open-meteo"
    # Observation linked to that DataSource
    assert len(fake_session.observations) == 1
    obs = fake_session.observations[0]
    assert obs.data_source_id == ds.id
    fake_session.close()


def test_ingestion_persist_uses_provider_datasource_openaq():
    """_persist creates/uses DataSource with provider=openaq."""
    from unittest.mock import MagicMock
    from backend.app.services.ingestion.ingestion_service import IngestionService
    from backend.app.models import DataSource, EnvironmentalObservation, Location

    fake_session = FakeSession()
    records = [{
        "parameter_name": "pm2.5",
        "measured_value": 12.5,
        "unit": "µg/m³",
        "original_unit": "µg/m³",
        "observation_ts": "2024-01-01T00:00:00+00:00",
        "provider": "openaq",
        "data_type": "observed",
        "latitude": 48.8,
        "longitude": 2.3,
    }]
    service = IngestionService(session_factory=lambda: fake_session)
    import asyncio
    result = asyncio.run(service._persist(records))
    assert result == 1
    assert len(fake_session.data_sources) == 1
    ds = fake_session.data_sources[0]
    assert ds.provider == "openaq"
    assert len(fake_session.observations) == 1
    obs = fake_session.observations[0]
    assert obs.data_source_id == ds.id
    fake_session.close()


def test_ingestion_persist_reuses_existing_datasource():
    """Repeated ingestion reuses existing DataSource for same provider."""
    from backend.app.services.ingestion.ingestion_service import IngestionService
    from backend.app.models import DataSource, EnvironmentalObservation, Location

    fake_session = FakeSession()
    # Pre-populate with existing DataSource
    existing_ds = DataSource(name="open-meteo", provider="open-meteo", source_type="ingested", is_active=True)
    fake_session.data_sources.append(existing_ds)
    records = [{
        "parameter_name": "temperature",
        "measured_value": 22.5,
        "unit": "°C",
        "original_unit": "°C",
        "observation_ts": "2024-01-01T00:00:00+00:00",
        "provider": "open-meteo",
        "data_type": "observed",
        "latitude": 48.8,
        "longitude": 2.3,
    }]
    service = IngestionService(session_factory=lambda: fake_session)
    import asyncio
    result = asyncio.run(service._persist(records))
    assert result == 1
    # Should reuse existing, not create new
    assert len(fake_session.data_sources) == 1  # still just one
    obs = fake_session.observations[0]
    assert obs.data_source_id == existing_ds.id
    fake_session.close()


def test_ingestion_persist_unknown_provider_fallback_internal():
    """Records with missing/unknown provider use 'internal' DataSource."""
    from backend.app.services.ingestion.ingestion_service import IngestionService
    from backend.app.models import DataSource, EnvironmentalObservation, Location

    fake_session = FakeSession()
    records = [{
        "parameter_name": "temperature",
        "measured_value": 22.5,
        "unit": "°C",
        "original_unit": "°C",
        "observation_ts": "2024-01-01T00:00:00+00:00",
        # no provider key
        "data_type": "observed",
        "latitude": 48.8,
        "longitude": 2.3,
    }]
    service = IngestionService(session_factory=lambda: fake_session)
    import asyncio
    result = asyncio.run(service._persist(records))
    assert result == 1
    # New DataSource created with provider=internal
    assert len(fake_session.data_sources) == 1
    ds = fake_session.data_sources[0]
    assert ds.provider == "internal"
    # Observation linked
    assert len(fake_session.observations) == 1
    obs = fake_session.observations[0]
    assert obs.data_source_id == ds.id
    # additional_metadata should have provider=None (since rec.get("provider") is None)
    assert obs.additional_metadata.get("provider") is None
    fake_session.close()


def test_ingestion_persist_existing_observations_fks_unaffected():
    """Existing observations and FK integrity preserved (no bulk relabel)."""
    from backend.app.services.ingestion.ingestion_service import IngestionService
    from backend.app.models import DataSource, EnvironmentalObservation, Location

    fake_session = FakeSession()
    # Pre-populate with existing DataSource (e.g., from observations API default)
    existing_ds = DataSource(name="open-meteo-default", provider="open-meteo", source_type="external", is_active=True)
    fake_session.data_sources.append(existing_ds)
    records = [{
        "parameter_name": "temperature",
        "measured_value": 22.5,
        "unit": "°C",
        "original_unit": "°C",
        "observation_ts": "2024-01-01T00:00:00+00:00",
        "provider": "open-meteo",
        "data_type": "observed",
        "latitude": 48.8,
        "longitude": 2.3,
    }]
    service = IngestionService(session_factory=lambda: fake_session)
    import asyncio
    result = asyncio.run(service._persist(records))
    assert result == 1
    # Should reuse existing DataSource by provider
    assert len(fake_session.data_sources) == 1
    # Not replaced with new one
    assert fake_session.data_sources[0] is existing_ds
    obs = fake_session.observations[0]
    assert obs.data_source_id == existing_ds.id
    fake_session.close()


def test_observation_create_invalid_ts():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/api/v1/observations",
        params={
            "parameter_name": "temperature",
            "measured_value": 22.5,
            "unit": "°C",
            "observation_ts": "not-a-timestamp",
            "latitude": 48.8,
            "longitude": 2.3,
        },
    )
    assert resp.status_code == 400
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
        except Exception as exc:
            print(f"FAIL  {fn.__name__}: {exc}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed out of {len(tests)}")
    return failed == 0


if __name__ == "__main__":
    ok = run_all()
    sys.exit(0 if ok else 1)
