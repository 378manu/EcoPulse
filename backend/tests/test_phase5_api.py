"""Phase 5 API endpoint tests (integration with TestClient + real DB).

Run with: python backend/tests/test_phase5_api.py
"""

import os
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app, raise_server_exceptions=False)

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


def test_geospatial_cells_endpoint():
    resp = client.get("/api/v1/geospatial/cells?limit=10")
    check("geospatial/cells status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("geospatial/cells ok", body.get("ok") is True)
        data = body.get("data", {})
        check("geospatial/cells has cells", isinstance(data.get("cells"), list))


def test_geospatial_cells_invalid_h3():
    resp = client.get("/api/v1/geospatial/cells/not-a-cell")
    check("geospatial/cells invalid h3 -> 400 or 404", resp.status_code in (400, 404))


def test_air_pollution_endpoint():
    resp = client.get("/api/v1/environmental-risk/air-pollution")
    check("air-pollution status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("air-pollution ok", body.get("ok") is True)


def test_heat_stress_endpoint():
    resp = client.get("/api/v1/environmental-risk/heat-stress")
    check("heat-stress status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("heat-stress ok", body.get("ok") is True)


def test_compound_stress_endpoint():
    resp = client.get("/api/v1/environmental-risk/compound-stress")
    check("compound-stress status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("compound-stress ok", body.get("ok") is True)


def test_hotspots_endpoint():
    resp = client.get("/api/v1/environmental-risk/hotspots")
    check("hotspots status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("hotspots ok", body.get("ok") is True)
        data = body.get("data", {})
        check("hotspots has counts", "counts" in data)


def test_openapi_has_phase5_routes():
    resp = client.get("/openapi.json")
    check("openapi status 200", resp.status_code == 200)
    if resp.status_code == 200:
        paths = resp.json()["paths"]
        check("openapi has /api/v1/geospatial/cells", "/api/v1/geospatial/cells" in paths)
        check("openapi has /api/v1/geospatial/cells/{h3_index}", "/api/v1/geospatial/cells/{h3_index}" in paths)
        check("openapi has /api/v1/environmental-risk/air-pollution", "/api/v1/environmental-risk/air-pollution" in paths)
        check("openapi has /api/v1/environmental-risk/heat-stress", "/api/v1/environmental-risk/heat-stress" in paths)
        check("openapi has /api/v1/environmental-risk/compound-stress", "/api/v1/environmental-risk/compound-stress" in paths)
        check("openapi has /api/v1/environmental-risk/hotspots", "/api/v1/environmental-risk/hotspots" in paths)


def main():
    test_geospatial_cells_endpoint()
    test_geospatial_cells_invalid_h3()
    test_air_pollution_endpoint()
    test_heat_stress_endpoint()
    test_compound_stress_endpoint()
    test_hotspots_endpoint()
    test_openapi_has_phase5_routes()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)