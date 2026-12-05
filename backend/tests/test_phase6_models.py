"""Phase 6.2 Digital Twin simulation model tests.

Covers model construction, required/nullable columns, enum values,
foreign-key and cascade relationships, unique constraints, JSONB fields,
existing model compatibility, and rolled-back PostgreSQL constraint checks
when the database is reachable.
"""

import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from sqlalchemy import UniqueConstraint  # noqa: E402
from sqlalchemy.dialects.postgresql import JSONB  # noqa: E402

from backend.database import Base  # noqa: E402
from backend.app.models import (  # noqa: E402
    BaselineReadinessState,
    CommunityReport,
    DataSource,
    EnvironmentalAlert,
    EnvironmentalObservation,
    InterventionType,
    Location,
    PersonalExposureProfile,
    ScenarioStatus,
    SimulationCellResult,
    SimulationIntervention,
    SimulationRun,
    SimulationScenario,
    UserProfile,
)


def test_simulation_models_import_and_tables():
    expected = {
        SimulationScenario: "simulation_scenario",
        SimulationIntervention: "simulation_intervention",
        SimulationRun: "simulation_run",
        SimulationCellResult: "simulation_cell_result",
    }
    for cls, tablename in expected.items():
        assert cls.__tablename__ == tablename
        assert tablename in Base.metadata.tables


def test_existing_models_remain_registered():
    existing_tables = {
        "data_source",
        "location",
        "environmental_observation",
        "environmental_alert",
        "community_report",
        "user_profile",
        "personal_exposure_profile",
    }
    metadata_tables = set(Base.metadata.tables.keys())
    assert existing_tables.issubset(metadata_tables)
    assert len([DataSource, Location, EnvironmentalObservation, EnvironmentalAlert, CommunityReport, UserProfile, PersonalExposureProfile]) == 7


def test_enum_values():
    assert {e.name: e.value for e in ScenarioStatus} == {
        "DRAFT": "draft",
        "ACTIVE": "active",
        "ARCHIVED": "archived",
    }
    assert {e.name: e.value for e in InterventionType} == {
        "TREE_CANOPY": "tree_canopy",
        "COOL_PAVEMENT": "cool_pavement",
        "TRAFFIC_REDUCTION": "traffic_reduction",
    }
    assert {e.name: e.value for e in BaselineReadinessState} == {
        "BASELINE_AVAILABLE": "baseline_available",
        "PARTIAL_BASELINE": "partial_baseline",
        "NO_BASELINE": "no_baseline",
    }


def test_model_construction_and_relationships():
    scenario_id = uuid4()
    run_id = uuid4()
    now = datetime.now(timezone.utc)

    scenario = SimulationScenario(
        id=scenario_id,
        name="Indiranagar Cooling Scenario",
        description="Prototype 2D simulation",
        city="Bengaluru",
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        status=ScenarioStatus.DRAFT,
    )
    intervention = SimulationIntervention(
        scenario=scenario,
        intervention_type=InterventionType.TREE_CANOPY,
        intensity_pct=25.0,
        parameters={"note": "uncalibrated"},
    )
    run = SimulationRun(
        id=run_id,
        scenario=scenario,
        executed_at=now,
        methodology_version="dt-v1.0",
        coefficients_snapshot={"calibration_status": "prototype_uncalibrated"},
        interventions_snapshot=[{"type": "tree_canopy", "intensity_pct": 25.0}],
        thresholds_snapshot={"air": "CPCB"},
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        include_neighbours_k=0,
        baseline_hours_back=24,
        baseline_window_start=now,
        baseline_window_end=now,
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        readiness_state=BaselineReadinessState.NO_BASELINE,
    )
    cell = SimulationCellResult(
        run=run,
        h3_index="876189251ffffff",
        resolution=7,
        readiness_state=BaselineReadinessState.NO_BASELINE,
        missing_reason="No measured observations",
        data_classification="unavailable_no_baseline",
        baseline_parameters={},
        simulated_parameters=None,
        baseline_risk={},
        simulated_risk=None,
        risk_delta=None,
    )

    assert intervention in scenario.interventions
    assert run in scenario.runs
    assert cell in run.cell_results
    assert cell.simulated_parameters is None
    assert cell.simulated_risk is None
    assert cell.risk_delta is None


def test_required_and_nullable_columns():
    s_cols = SimulationScenario.__table__.columns
    assert s_cols["name"].nullable is False
    assert s_cols["city"].nullable is False
    assert s_cols["h3_resolution"].nullable is False
    assert s_cols["target_h3_cells"].nullable is False
    assert s_cols["status"].nullable is False
    assert s_cols["description"].nullable is True
    assert s_cols["user_profile_id"].nullable is True

    i_cols = SimulationIntervention.__table__.columns
    assert i_cols["scenario_id"].nullable is False
    assert i_cols["intervention_type"].nullable is False
    assert i_cols["intensity_pct"].nullable is False
    assert i_cols["parameters"].nullable is True

    r_cols = SimulationRun.__table__.columns
    assert r_cols["scenario_id"].nullable is False
    assert r_cols["executed_at"].nullable is False
    assert r_cols["methodology_version"].nullable is False
    assert r_cols["coefficients_snapshot"].nullable is False
    assert r_cols["interventions_snapshot"].nullable is False
    assert r_cols["thresholds_snapshot"].nullable is False
    assert r_cols["h3_resolution"].nullable is False
    assert r_cols["target_h3_cells"].nullable is False
    assert r_cols["include_neighbours_k"].nullable is False
    assert r_cols["baseline_hours_back"].nullable is True
    assert r_cols["baseline_window_start"].nullable is True
    assert r_cols["baseline_window_end"].nullable is False
    assert r_cols["air_threshold_set"].nullable is False
    assert r_cols["air_scoring_method"].nullable is False
    assert r_cols["readiness_state"].nullable is False
    assert r_cols["summary_metrics"].nullable is True

    c_cols = SimulationCellResult.__table__.columns
    assert c_cols["run_id"].nullable is False
    assert c_cols["h3_index"].nullable is False
    assert c_cols["resolution"].nullable is False
    assert c_cols["readiness_state"].nullable is False
    assert c_cols["missing_reason"].nullable is True
    assert c_cols["data_classification"].nullable is False
    assert c_cols["baseline_parameters"].nullable is False
    assert c_cols["simulated_parameters"].nullable is True
    assert c_cols["baseline_risk"].nullable is False
    assert c_cols["simulated_risk"].nullable is True
    assert c_cols["risk_delta"].nullable is True


def test_jsonb_columns():
    jsonb_checks = [
        (SimulationScenario, ["target_h3_cells"]),
        (SimulationIntervention, ["parameters"]),
        (SimulationRun, ["coefficients_snapshot", "interventions_snapshot", "thresholds_snapshot", "target_h3_cells", "summary_metrics"]),
        (SimulationCellResult, ["baseline_parameters", "simulated_parameters", "baseline_risk", "simulated_risk", "risk_delta"]),
    ]
    for model, col_names in jsonb_checks:
        cols = model.__table__.columns
        for name in col_names:
            assert isinstance(cols[name].type, JSONB), f"{model.__tablename__}.{name} is not JSONB"


def test_foreign_keys_cascades_and_unique_constraints():
    scenario_fks = {fk.column.table.name: fk for fk in SimulationScenario.__table__.foreign_keys}
    assert "user_profile" in scenario_fks
    assert scenario_fks["user_profile"].ondelete == "SET NULL"

    interv_fks = {fk.column.table.name: fk for fk in SimulationIntervention.__table__.foreign_keys}
    assert "simulation_scenario" in interv_fks
    assert interv_fks["simulation_scenario"].ondelete == "CASCADE"

    run_fks = {fk.column.table.name: fk for fk in SimulationRun.__table__.foreign_keys}
    assert "simulation_scenario" in run_fks
    assert run_fks["simulation_scenario"].ondelete == "CASCADE"

    cell_fks = {fk.column.table.name: fk for fk in SimulationCellResult.__table__.foreign_keys}
    assert "simulation_run" in cell_fks
    assert cell_fks["simulation_run"].ondelete == "CASCADE"

    # ORM delete-orphan cascades
    assert SimulationScenario.interventions.property.cascade.delete_orphan is True
    assert SimulationScenario.runs.property.cascade.delete_orphan is True
    assert SimulationRun.cell_results.property.cascade.delete_orphan is True

    # Unique constraint on (run_id, h3_index)
    uqs = [
        c for c in SimulationCellResult.__table__.constraints
        if isinstance(c, UniqueConstraint)
    ]
    assert any(
        c.name == "uq_simulation_cell_result_run_h3"
        and [col.name for col in c.columns] == ["run_id", "h3_index"]
        for c in uqs
    )

    # Useful indexes
    assert "ix_simulation_intervention_scenario_id" in {i.name for i in SimulationIntervention.__table__.indexes}
    assert "ix_simulation_run_scenario_id" in {i.name for i in SimulationRun.__table__.indexes}
    assert "ix_simulation_cell_result_run_id" in {i.name for i in SimulationCellResult.__table__.indexes}
    assert "ix_simulation_cell_result_h3_index" in {i.name for i in SimulationCellResult.__table__.indexes}


def test_live_db_constraints_and_cascade_rolled_back():
    """Verify PostgreSQL persistence, JSONB, unique constraint, and cascade delete inside a rolled-back transaction."""
    from sqlalchemy import create_engine
    from sqlalchemy.exc import IntegrityError, SQLAlchemyError
    from sqlalchemy.orm import Session
    from backend.config import settings

    try:
        engine = create_engine(settings.database_url)
        conn = engine.connect()
    except SQLAlchemyError:
        return  # DB unreachable in offline sandbox

    tx = conn.begin()
    session = Session(bind=conn)
    try:
        now = datetime.now(timezone.utc)
        scenario = SimulationScenario(
            name="Test Rollback Scenario",
            city="Bengaluru",
            h3_resolution=7,
            target_h3_cells=["876189251ffffff"],
            status=ScenarioStatus.ACTIVE,
        )
        intervention = SimulationIntervention(
            scenario=scenario,
            intervention_type=InterventionType.COOL_PAVEMENT,
            intensity_pct=40.0,
            parameters={"albedo": 0.4},
        )
        run = SimulationRun(
            scenario=scenario,
            executed_at=now,
            methodology_version="dt-v1.0",
            coefficients_snapshot={"cool_pavement": -0.025},
            interventions_snapshot=[{"type": "cool_pavement", "intensity_pct": 40.0}],
            thresholds_snapshot={"heat": 35.0},
            h3_resolution=7,
            target_h3_cells=["876189251ffffff"],
            include_neighbours_k=0,
            baseline_hours_back=24,
            baseline_window_start=now,
            baseline_window_end=now,
            air_threshold_set="CPCB",
            air_scoring_method="linear",
            readiness_state=BaselineReadinessState.NO_BASELINE,
        )
        cell1 = SimulationCellResult(
            run=run,
            h3_index="876189251ffffff",
            resolution=7,
            readiness_state=BaselineReadinessState.NO_BASELINE,
            missing_reason="No Bengaluru observations",
            data_classification="unavailable_no_baseline",
            baseline_parameters={},
            simulated_parameters=None,
            baseline_risk={},
            simulated_risk=None,
            risk_delta=None,
        )
        session.add_all([scenario, intervention, run, cell1])
        session.flush()

        # Test unique constraint on (run_id, h3_index) using a SAVEPOINT
        sp = session.begin_nested()
        dup = SimulationCellResult(
            run_id=run.id,
            h3_index="876189251ffffff",
            resolution=7,
            readiness_state=BaselineReadinessState.NO_BASELINE,
            data_classification="unavailable_no_baseline",
            baseline_parameters={},
            baseline_risk={},
        )
        session.add(dup)
        raised_unique = False
        try:
            session.flush()
        except IntegrityError:
            raised_unique = True
            sp.rollback()
        assert raised_unique, "Expected IntegrityError on duplicate (run_id, h3_index)"

        # Test cascade delete from scenario -> interventions, runs, cell_results
        session.delete(scenario)
        session.flush()
        assert session.get(SimulationRun, run.id) is None
        assert session.get(SimulationIntervention, intervention.id) is None
        assert session.get(SimulationCellResult, cell1.id) is None
    finally:
        session.close()
        tx.rollback()
        conn.close()
        engine.dispose()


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
    sys.exit(0 if run_all() else 1)
