import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app, raise_server_exceptions=False)

paths = [
    "/api/v1/health",
    "/api/v1/geospatial/cells",
    "/api/v1/geospatial/cells/871fb4609ffffff",
    "/api/v1/environmental-risk/air-pollution",
    "/api/v1/environmental-risk/heat-stress",
    "/api/v1/environmental-risk/compound-stress",
    "/api/v1/environmental-risk/hotspots",
]
for p in paths:
    resp = client.get(p)
    print(f"{p} -> {resp.status_code}")

# Also get openapi paths
resp = client.get("/openapi.json")
if resp.status_code == 200:
    import json
    body = resp.json()
    for path in body.get("paths", {}):
        print(f"OpenAPI path: {path}")