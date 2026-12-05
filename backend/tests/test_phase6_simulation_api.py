"""Phase 6.4 Simulation API endpoint tests (integration with TestClient + real DB).

Run with: python backend/tests/test_phase6_simulation_api.py
"""

import os
import sys
import math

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


def test_scenario_create_basic():
    """Test creating a basic scenario with interventions."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "api_test_scenario",
            "description": "Test scenario from API",
            "interventions": [
                {"intervention_type": "tree_canopy", "intensity_pct": 20.0},
                {"intervention_type": "cool_pavement", "intensity_pct": 40.0},
            ],
        },
    )
    check("create scenario status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("create scenario has id", "id" in body)
        check("create scenario name matches", body.get("name") == "api_test_scenario")
        check("create scenario has interventions", isinstance(body.get("interventions"), list))
        check("create scenario intervention count", len(body.get("interventions", [])) == 2)
        check("create scenario tree_canopy present", any(
            i["intervention_type"] == "tree_canopy" for i in body.get("interventions", [])
        ))
        check("create scenario cool_pavement present", any(
            i["intervention_type"] == "cool_pavement" for i in body.get("interventions", [])
        ))
        return body.get("id")
    return None


def test_scenario_create_with_h3_cells():
    """Test creating a scenario with target H3 cells."""
    # Use a valid H3 cell index (we'll use one from the database observations)
    # First, let's create one without cells and then check the response
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "api_test_with_cells",
            "description": "Test with H3 cells",
            "h3_resolution": 7,
            "target_h3_cells": ["8a2a1072b59ffff"],  # Valid H3 cell format
            "interventions": [
                {"intervention_type": "traffic_reduction", "intensity_pct": 30.0},
            ],
        },
    )
    check("create scenario with cells status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("create scenario has target_h3_cells", body.get("target_h3_cells") == ["8a2a1072b59ffff"])
        check("create scenario has h3_resolution", body.get("h3_resolution") == 7)
        return body.get("id")
    return None


def test_scenario_list():
    """Test listing scenarios."""
    resp = client.get("/api/v1/simulation/scenarios")
    check("list scenarios status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("list scenarios returns list", isinstance(body, list))
        # Should have at least the ones we created
        check("list scenarios has our test scenarios", len(body) >= 1)


def test_scenario_get():
    """Test getting a single scenario."""
    # First create a scenario to get
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "get_test_scenario",
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": 10.0}],
        },
    )
    if resp.status_code != 200:
        check("create for get test", False)
        return

    scenario_id = resp.json()["id"]
    resp = client.get(f"/api/v1/simulation/scenarios/{scenario_id}")
    check("get scenario status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("get scenario id matches", body.get("id") == scenario_id)
        check("get scenario name matches", body.get("name") == "get_test_scenario")
        check("get scenario has interventions", isinstance(body.get("interventions"), list))


def test_scenario_invalid_id():
    """Test getting a scenario with invalid ID format."""
    resp = client.get("/api/v1/simulation/scenarios/not-a-uuid")
    check("invalid scenario id -> 400", resp.status_code == 400)


def test_scenario_missing():
    """Test getting a non-existent scenario."""
    import uuid
    resp = client.get(f"/api/v1/simulation/scenarios/{uuid.uuid4()}")
    check("missing scenario -> 404", resp.status_code == 404)


def test_invalid_intervention_type():
    """Test creating scenario with invalid intervention type."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "bad_intervention",
            "interventions": [{"intervention_type": "invalid_type", "intensity_pct": 10.0}],
        },
    )
    check("invalid intervention type -> 422 or 400", resp.status_code in (400, 422))


def test_invalid_intensity_negative():
    """Test creating scenario with negative intensity."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "bad_intensity",
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": -5.0}],
        },
    )
    check("negative intensity -> 422 or 400", resp.status_code in (400, 422))


def test_schema_validates_nan_intensity():
    """Test that Pydantic schema rejects NaN intensity at validation level."""
    from backend.app.schemas.simulation import InterventionCreate
    try:
        InterventionCreate(intervention_type="tree_canopy", intensity_pct=float("nan"))
        check("schema rejects NaN intensity", False)
    except Exception:
        check("schema rejects NaN intensity", True)

    try:
        InterventionCreate(intervention_type="tree_canopy", intensity_pct=float("inf"))
        check("schema rejects inf intensity", False)
    except Exception:
        check("schema rejects inf intensity", True)

    try:
        InterventionCreate(intervention_type="tree_canopy", intensity_pct=True)
        check("schema rejects bool intensity", False)
    except Exception:
        check("schema rejects bool intensity", True)

    # Zero should be valid
    try:
        iv = InterventionCreate(intervention_type="tree_canopy", intensity_pct=0.0)
        check("schema accepts zero intensity", iv.intensity_pct == 0.0)
    except Exception:
        check("schema accepts zero intensity", False)

    # Boundary values should be valid
    try:
        iv = InterventionCreate(intervention_type="tree_canopy", intensity_pct=100.0)
        check("schema accepts 100 intensity", iv.intensity_pct == 100.0)
    except Exception:
        check("schema accepts 100 intensity", False)


def test_run_scenario_no_baseline():
    """Test running a scenario with no target cells (no baseline)."""
    # Create scenario with no target cells
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "run_no_baseline",
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": 20.0}],
        },
    )
    if resp.status_code != 200:
        check("create scenario for no-baseline run", False)
        return

    scenario_id = resp.json()["id"]

    # Run simulation
    resp = client.post(f"/api/v1/simulation/scenarios/{scenario_id}/run")
    check("run no-baseline status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("run has id", "id" in body)
        check("run readiness no_baseline", body.get("readiness_state") == "no_baseline")
        check("run cell_count 0", body.get("cell_count") == 0)
        return body.get("id")
    return None


def test_run_scenario_missing():
    """Test running a non-existent scenario."""
    import uuid
    resp = client.post(f"/api/v1/simulation/scenarios/{uuid.uuid4()}/run")
    check("run missing scenario -> 404", resp.status_code == 404)


def test_run_list():
    """Test listing runs for a scenario."""
    # Create and run a scenario first
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "run_list_test",
            "interventions": [{"intervention_type": "cool_pavement", "intensity_pct": 20.0}],
        },
    )
    if resp.status_code != 200:
        check("create scenario for run list", False)
        return

    scenario_id = resp.json()["id"]
    client.post(f"/api/v1/simulation/scenarios/{scenario_id}/run")

    resp = client.get(f"/api/v1/simulation/scenarios/{scenario_id}/runs")
    check("list runs status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("list runs has runs key", "runs" in body)
        check("list runs has total key", "total" in body)
        check("list runs runs is list", isinstance(body.get("runs"), list))
        check("list runs has at least 1 run", len(body.get("runs", [])) >= 1)


def test_get_run_detail():
    """Test getting run details."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "get_run_test",
            "interventions": [{"intervention_type": "traffic_reduction", "intensity_pct": 15.0}],
        },
    )
    if resp.status_code != 200:
        check("create scenario for get run", False)
        return

    scenario_id = resp.json()["id"]
    run_resp = client.post(f"/api/v1/simulation/scenarios/{scenario_id}/run")
    if run_resp.status_code != 200:
        check("run scenario for get run", False)
        return

    run_id = run_resp.json()["id"]
    resp = client.get(f"/api/v1/simulation/runs/{run_id}")
    check("get run status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("get run id matches", body.get("id") == run_id)
        check("get run has scenario_id", "scenario_id" in body)
        check("get run has readiness_state", "readiness_state" in body)
        check("get run has methodology_version", "methodology_version" in body)


def test_get_run_cells():
    """Test getting cell results for a run."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "get_cells_test",
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": 25.0}],
        },
    )
    if resp.status_code != 200:
        check("create scenario for get cells", False)
        return

    scenario_id = resp.json()["id"]
    run_resp = client.post(f"/api/v1/simulation/scenarios/{scenario_id}/run")
    if run_resp.status_code != 200:
        check("run scenario for get cells", False)
        return

    run_id = run_resp.json()["id"]
    resp = client.get(f"/api/v1/simulation/runs/{run_id}/cells")
    check("get cells status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("get cells returns list", isinstance(body, list))
        # With no target cells, should be empty list
        check("get cells empty for no-baseline", body == [])


def test_get_run_invalid_id():
    """Test getting run with invalid ID format."""
    resp = client.get("/api/v1/simulation/runs/not-a-uuid")
    check("get run invalid id -> 400", resp.status_code == 400)


def test_get_run_missing():
    """Test getting non-existent run."""
    import uuid
    resp = client.get(f"/api/v1/simulation/runs/{uuid.uuid4()}")
    check("get missing run -> 404", resp.status_code == 404)


def test_get_cells_invalid_run():
    """Test getting cells for invalid run ID."""
    resp = client.get("/api/v1/simulation/runs/not-a-uuid/cells")
    check("get cells invalid run id -> 400", resp.status_code == 400)


def test_get_cells_missing_run():
    """Test getting cells for non-existent run."""
    import uuid
    resp = client.get(f"/api/v1/simulation/runs/{uuid.uuid4()}/cells")
    check("get cells missing run -> 404", resp.status_code == 404)


def test_invalid_h3_cell():
    """Test creating scenario with invalid H3 cell."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "bad_h3",
            "target_h3_cells": ["not-a-valid-h3-cell"],
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": 10.0}],
        },
    )
    check("invalid H3 cell -> 422 or 400", resp.status_code in (400, 422))


def test_scenario_history():
    """Test getting scenario history."""
    resp = client.post(
        "/api/v1/simulation/scenarios",
        json={
            "name": "history_test",
            "interventions": [{"intervention_type": "tree_canopy", "intensity_pct": 10.0}],
        },
    )
    if resp.status_code != 200:
        check("create scenario for history", False)
        return

    scenario_id = resp.json()["id"]
    client.post(f"/api/v1/simulation/scenarios/{scenario_id}/run")

    resp = client.get(f"/api/v1/simulation/scenarios/{scenario_id}/history")
    check("get history status 200", resp.status_code == 200)
    if resp.status_code == 200:
        body = resp.json()
        check("history has scenario_id", "scenario_id" in body)
        check("history has scenario_name", "scenario_name" in body)
        check("history has total_runs", "total_runs" in body)
        check("history total_runs >= 1", body.get("total_runs", 0) >= 1)


def test_scenario_history_missing():
    """Test getting history for missing scenario."""
    import uuid
    resp = client.get(f"/api/v1/simulation/scenarios/{uuid.uuid4()}/history")
    check("history missing scenario -> 404", resp.status_code == 404)


def main():
    print("=" * 60)
    print("PHASE 6.4 SIMULATION API TESTS")
    print("=" * 60)

    print("\n--- Scenario Creation ---")
    test_scenario_create_basic()
    test_scenario_create_with_h3_cells()

    print("\n--- Scenario Listing/Retrieval ---")
    test_scenario_list()
    test_scenario_get()
    test_scenario_invalid_id()
    test_scenario_missing()

    print("\n--- Intervention Validation ---")
    test_invalid_intervention_type()
    test_invalid_intensity_negative()
    test_schema_validates_nan_intensity()

    print("\n--- H3 Cell Validation ---")
    test_invalid_h3_cell()

    print("\n--- Simulation Run (No Baseline) ---")
    test_run_scenario_no_baseline()
    test_run_scenario_missing()

    print("\n--- Run Listing/Retrieval ---")
    test_run_list()
    test_get_run_detail()
    test_get_run_invalid_id()
    test_get_run_missing()

    print("\n--- Cell Results ---")
    test_get_run_cells()
    test_get_cells_invalid_run()
    test_get_cells_missing_run()

    print("\n--- History ---")
    test_scenario_history()
    test_scenario_history_missing()

    print(f"\n{'=' * 60}")
    print(f"RESULTS: {passed} passed, {failed} failed out of {passed + failed}")
    print(f"{'=' * 60}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
