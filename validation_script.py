"""Read-only real PostgreSQL integration validation for EcoPulse ingestion provider-tagging fix."""
from __future__ import annotations

import os
os.environ["DATABASE_URL"] = "postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db"

from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func
from uuid import uuid4

from backend.database import SessionLocal
from backend.app.models import DataSource, EnvironmentalObservation, Location
from backend.app.models import SimulationScenario, SimulationIntervention
from backend.app.models.simulation import InterventionType
from backend.app.services.aggregation import aggregate_observations
from backend.app.services.simulation.engine import run_simulation

def main():
    session = SessionLocal()
    try:
        # 1. Observation counts grouped by DataSource.provider
        print("=== 1. Observation counts by DataSource.provider ===")
        stmt = (
            select(DataSource.provider, func.count(EnvironmentalObservation.id))
            .join(EnvironmentalObservation, EnvironmentalObservation.data_source_id == DataSource.id)
            .group_by(DataSource.provider)
            .order_by(func.count(EnvironmentalObservation.id).desc())
        )
        result = session.execute(stmt).all()
        for provider, count in result:
            print(f"  {provider}: {count}")
        total = sum(c for _, c in result)
        print(f"  TOTAL: {total}")

        # 2. New observations created after the fix
        print()
        print("=== 2. Recent observations (last 7 days) ===")
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        stmt = (
            select(DataSource.provider, func.count(EnvironmentalObservation.id))
            .join(EnvironmentalObservation, EnvironmentalObservation.data_source_id == DataSource.id)
            .where(EnvironmentalObservation.retrieval_ts >= week_ago)
            .group_by(DataSource.provider)
        )
        result = session.execute(stmt).all()
        for provider, count in result:
            print(f"  {provider}: {count}")

        # Also show most recent retrieval_ts overall
        stmt = select(func.max(EnvironmentalObservation.retrieval_ts))
        max_ts = session.execute(stmt).scalar()
        print(f"  Most recent retrieval_ts: {max_ts}")
        stmt = select(func.min(EnvironmentalObservation.retrieval_ts))
        min_ts = session.execute(stmt).scalar()
        print(f"  Earliest retrieval_ts: {min_ts}")

        # 3. Open-Meteo observations - check DataSource.provider
        print()
        print("=== 3. Open-Meteo observations (DataSource.provider = 'open-meteo') ===")
        stmt = (
            select(EnvironmentalObservation)
            .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
            .where(DataSource.provider == "open-meteo")
            .limit(5)
        )
        result = session.execute(stmt).scalars().all()
        print(f"  Sample count: {len(result)}")
        for obs in result:
            meta = obs.additional_metadata or {}
            print(f"  param={obs.parameter_name} val={obs.measured_value} "
                  f"ds_provider={obs.data_source.provider} "
                  f"meta_provider={meta.get('provider')} "
                  f"quality={obs.quality_status} ts={obs.observation_ts}")

        # 4. OpenAQ observations
        print()
        print("=== 4. OpenAQ observations (DataSource.provider = 'openaq') ===")
        stmt = (
            select(EnvironmentalObservation)
            .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
            .where(DataSource.provider == "openaq")
        )
        result = session.execute(stmt).scalars().all()
        print(f"  Count: {len(result)}")

        # 5. Internal observations (historical)
        print()
        print("=== 5. Historical internal observations (DataSource.provider = 'internal') ===")
        stmt = (
            select(EnvironmentalObservation)
            .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
            .where(DataSource.provider == "internal")
            .limit(3)
        )
        result = session.execute(stmt).scalars().all()
        internal_count_stmt = (
            select(func.count(EnvironmentalObservation.id))
            .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
            .where(DataSource.provider == "internal")
        )
        internal_count = session.execute(internal_count_stmt).scalar()
        print(f"  Total count: {internal_count}")
        for obs in result:
            meta = obs.additional_metadata or {}
            print(f"  param={obs.parameter_name} val={obs.measured_value} "
                  f"ds_provider={obs.data_source.provider} "
                  f"meta_provider={meta.get('provider')} "
                  f"quality={obs.quality_status}")

        # 6. Run aggregate_observations() against the database
        print()
        print("=== 6. aggregate_observations() against database ===")
        agg_result = aggregate_observations(session)
        total_cells = len(agg_result)
        total_param_agg = sum(len(params) for params in agg_result.values())
        print(f"  Total H3 cells: {total_cells}")
        print(f"  Total param-aggregations: {total_param_agg}")
        for cell_id, params_map in list(agg_result.items()):
            for param_name, cell_agg in params_map.items():
                print(f"  cell={cell_id} param={param_name} "
                      f"data_sources={cell_agg.data_sources} "
                      f"source_provider_map={cell_agg.source_provider_map} "
                      f"count={cell_agg.count}")

        # 7. Verify source_provider_map for each H3 cell
        print()
        print("=== 7. source_provider_map verification per H3 cell ===")
        all_providers = set()
        for cell_id, params_map in agg_result.items():
            for param_name, cell_agg in params_map.items():
                providers = set(cell_agg.source_provider_map.values())
                providers.discard(None)
                all_providers.update(providers)
                print(f"  cell={cell_id} param={param_name} providers={sorted(providers)}")
        print(f"  All unique providers across cells: {sorted(all_providers)}")

        # 8. Run test scenario in rollback transaction
        print()
        print("=== 8. Test scenario with eligible cells (rollback transaction) ===")
        # Create a test scenario via the ORM in a transaction that we roll back
        from backend.app.models.simulation import SimulationScenario, SimulationIntervention
        from uuid import uuid4

        # Use a known eligible cell from aggregation
        eligible_cells = list(agg_result.keys())[:5] if agg_result else []
        print(f"  Using eligible cells: {eligible_cells}")

        # Create scenario in a savepoint-like transaction (we'll roll back at the end)
        scenario = SimulationScenario(
            name="validation-test-scenario",
            description="Read-only validation scenario - will be rolled back",
            target_h3_cells=eligible_cells,
            h3_resolution=7,
        )
        intervention = SimulationIntervention(
            scenario_id=scenario.id,
            intervention_type=InterventionType.TREE_CANOPY,
            intensity_pct=20.0,
        )
        scenario.interventions = [intervention]
        session.add(scenario)
        session.flush()

        print(f"  Created scenario id={scenario.id}")

        # Run simulation - this does NOT write to DB
        sim_result = run_simulation(session, str(scenario.id))
        readiness_state = sim_result["run_readiness_state"]
        print(f"  Run readiness_state: {readiness_state}")
        cell_results = sim_result["cell_results"]
        print(f"  cell_results count: {len(cell_results)}")

        # 9. Report readiness states and BASELINE_AVAILABLE cells
        print()
        print("=== 9. Readiness states per cell ===")
        baseline_cells = []
        for cell in cell_results:
            rstate = cell["readiness_state"]
            print(f"  cell={cell['h3_index']} readiness={rstate} "
                  f"provenance={cell.get('data_classification', 'N/A')} "
                  f"missing={cell.get('missing_reason', 'N/A')}")
            if rstate == "baseline_available":
                baseline_cells.append(cell["h3_index"])
        print(f"  Cells reaching BASELINE_AVAILABLE: {len(baseline_cells)} / {len(cell_results)}")
        if baseline_cells:
            print(f"  BASELINE_AVAILABLE cells: {baseline_cells}")

        # 10. Inspect simulated_parameters, simulated_risk, risk_delta, CSI
        print()
        print("=== 10. Simulated outputs inspection ===")
        for cell in cell_results:
            print(f"  cell={cell['h3_index']}:")
            print(f"    simulated_params: {'PRESENT' if cell.get('simulated_params') is not None else 'None'}")
            print(f"    simulated_risk: {'PRESENT' if cell.get('simulated_risk') is not None else 'None'}")
            print(f"    risk_delta: {'PRESENT' if cell.get('risk_delta') is not None else 'None'}")
            baseline_risk = cell.get("baseline_risk") or {}
            csi = baseline_risk.get("compound_stress")
            print(f"    baseline CSI: {csi}")
            if cell.get("simulated_params") is not None:
                print(f"    simulated_params keys: {list(cell['simulated_params'].keys())[:5]}")
            if cell.get("risk_delta") is not None:
                print(f"    risk_delta: {cell['risk_delta']}")

        # 11. Confirm no existing records were modified
        print()
        print("=== 11. Confirm no existing records modified ===")
        # Roll back the scenario creation
        session.rollback()
        print(f"  Transaction rolled back - scenario not persisted")

        # Re-query to verify counts unchanged
        stmt = select(func.count(EnvironmentalObservation.id))
        obs_count = session.execute(stmt).scalar()
        print(f"  Post-validation observation count: {obs_count} (should match earlier)")

        stmt = select(func.count(SimulationScenario.id))
        scen_count = session.execute(stmt).scalar()
        print(f"  Scenario count (post-rollback): {scen_count}")

    finally:
        session.close()

if __name__ == "__main__":
    main()