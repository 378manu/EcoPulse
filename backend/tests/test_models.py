"""Database model and Alembic schema tests.

Run with:
    python backend/tests/test_models.py
"""

import os
import re
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)


def test_models_import():
    """All active model classes must import successfully."""
    from backend.app.models import (
        CSIResult,
        CellRiskResult,
        DataSource,
        EnvironmentalObservation,
        Location,
        RecommendationLog,
        UserProfile,
    )

    classes = [
        DataSource,
        EnvironmentalObservation,
        Location,
        CellRiskResult,
        CSIResult,
        RecommendationLog,
        UserProfile,
    ]
    assert len(classes) == 7
    for cls in classes:
        assert cls.__name__


def test_model_table_names():
    """Each active model must have the expected __tablename__."""
    from backend.app.models import (
        CSIResult,
        CellRiskResult,
        DataSource,
        EnvironmentalObservation,
        Location,
        RecommendationLog,
        UserProfile,
    )

    expected = {
        DataSource: "data_source",
        Location: "location",
        EnvironmentalObservation: "environmental_observation",
        CellRiskResult: "cell_risk_result",
        CSIResult: "csi_result",
        RecommendationLog: "recommendation_log",
        UserProfile: "user_profiles",
    }
    for cls, tablename in expected.items():
        assert cls.__tablename__ == tablename


def test_model_metadata_registered():
    """All active models must be registered on Base.metadata."""
    from backend.database import Base
    import backend.app.models  # noqa: F401

    metadata_tables = set(Base.metadata.tables.keys())
    expected_tables = {
        "data_source",
        "location",
        "environmental_observation",
        "cell_risk_result",
        "csi_result",
        "recommendation_log",
        "user_profiles",
    }
    assert metadata_tables == expected_tables


def test_column_types():
    """Verify key columns exist on active models."""
    from backend.app.models import CSIResult, CellRiskResult, DataSource, Location

    assert "name" in DataSource.__table__.columns
    assert "provider" in DataSource.__table__.columns
    assert "is_active" in DataSource.__table__.columns

    assert "latitude" in Location.__table__.columns
    assert "longitude" in Location.__table__.columns
    assert "geom" in Location.__table__.columns

    assert "h3_index" in CellRiskResult.__table__.columns
    assert "readiness_status" in CellRiskResult.__table__.columns
    assert "methodology_version" in CSIResult.__table__.columns


def test_primary_keys_and_uniqueness():
    """Verify PKs and uniqueness constraints."""
    from backend.app.models import DataSource

    for col in DataSource.__table__.columns:
        if col.name == "name":
            assert col.unique is True


def test_foreign_keys_exist():
    """Verify foreign key constraints exist where required."""
    from backend.app.models import CSIResult, EnvironmentalObservation, RecommendationLog

    assert len(list(EnvironmentalObservation.__table__.foreign_keys)) >= 2
    assert len(list(CSIResult.__table__.foreign_keys)) >= 1
    assert len(list(RecommendationLog.__table__.foreign_keys)) >= 1


def test_config_has_required_fields():
    """Configuration must have required fields set."""
    from backend.config import settings

    assert settings.database_url is not None
    assert settings.environment in {"development", "production"}
    assert settings.api_v1_prefix == "/api/v1"


def test_alembic_migration_exists():
    """Alembic must contain the migration chain."""
    migration_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    migrations = [
        f for f in os.listdir(migration_dir) if f.endswith(".py") and f != "__init__.py"
    ]
    assert len(migrations) >= 5


def test_env_var_available():
    """Database URL must be configured."""
    from backend.config import settings

    assert settings.database_url is not None
    assert "ecopulse_db" in settings.database_url


def test_migration_has_postgis_extension():
    """Initial migration must create PostGIS extension."""
    migration_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
        "1a2b3c4d5e6f_initial_schema.py",
    )
    assert os.path.exists(migration_file)
    with open(migration_file, "r", encoding="utf-8") as f:
        content = f.read()
    assert "CREATE EXTENSION IF NOT EXISTS postgis" in content


def test_migration_has_gist_indexes():
    """Migrations must create GiST indexes on geography columns."""
    versions_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    with open(os.path.join(versions_dir, "1a2b3c4d5e6f_initial_schema.py"), "r", encoding="utf-8") as f:
        init_content = f.read()
    with open(os.path.join(versions_dir, "7c3a9b2e1f04_add_cell_and_csi_results.py"), "r", encoding="utf-8") as f:
        cell_content = f.read()

    assert "idx_location_geom" in init_content
    assert 'postgresql_using="gist"' in init_content
    assert "idx_cell_risk_result_geom" in cell_content
    assert 'postgresql_using="gist"' in cell_content


def test_migration_has_all_tables():
    """Initial + cell/CSI migrations create active tables."""
    versions_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    combined = ""
    for name in (
        "1a2b3c4d5e6f_initial_schema.py",
        "7c3a9b2e1f04_add_cell_and_csi_results.py",
        "d4f8a2c1e6b9_add_user_profiles_table.py",
    ):
        with open(os.path.join(versions_dir, name), "r", encoding="utf-8") as f:
            combined += f.read()

    create_table_blocks = re.findall(r'op\.create_table\(\s*"([^"]+)"', combined)
    for table in (
        "data_source",
        "location",
        "environmental_observation",
        "cell_risk_result",
        "csi_result",
        "recommendation_log",
        "user_profiles",
    ):
        assert table in create_table_blocks, f"Table {table} missing from migrations"


def test_migration_matches_database():
    """If database is reachable, verify Alembic head and active table set match."""
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.exc import SQLAlchemyError
        from backend.config import settings
    except Exception:
        return

    try:
        engine = create_engine(settings.database_url)
        with engine.connect() as conn:
            row = conn.execute(text("SELECT version_num FROM alembic_version")).fetchone()
            result = conn.execute(
                text(
                    """
                    SELECT tablename FROM pg_tables WHERE schemaname='public'
                    AND tablename NOT IN ('alembic_version', 'spatial_ref_sys')
                    ORDER BY tablename
                    """
                )
            )
            tables = sorted([r[0] for r in result.fetchall()])
    except SQLAlchemyError:
        return

    assert row is not None, "No alembic_version row"
    assert row[0] == "f1a2b3c4d5e6", f"Expected head f1a2b3c4d5e6, got {row[0]}"

    expected = sorted(
        [
            "cell_risk_result",
            "csi_result",
            "data_source",
            "environmental_observation",
            "location",
            "recommendation_log",
            "user_profiles",
        ]
    )
    assert tables == expected, f"Tables {tables} != {expected}"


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
