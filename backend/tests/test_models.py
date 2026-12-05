"""Phase 3 database model tests.

Offline tests only - no live PostgreSQL required.
"""

import os
import sys

# Ensure the repository root is importable
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)


def test_models_import():
    """All model classes must import successfully."""
    from backend.app.models import (
        DataSource,
        EnvironmentalObservation,
        Location,
        EnvironmentalAlert,
        CommunityReport,
        UserProfile,
        PersonalExposureProfile,
    )
    classes = [
        DataSource,
        EnvironmentalObservation,
        Location,
        EnvironmentalAlert,
        CommunityReport,
        UserProfile,
        PersonalExposureProfile,
    ]
    assert len(classes) == 7
    for cls in classes:
        assert cls.__name__


def test_model_table_names():
    """Each model must have a valid __tablename__."""
    from backend.app.models import (
        DataSource,
        EnvironmentalObservation,
        Location,
        EnvironmentalAlert,
        CommunityReport,
        UserProfile,
        PersonalExposureProfile,
    )
    expected = {
        DataSource: "data_source",
        Location: "location",
        EnvironmentalObservation: "environmental_observation",
        EnvironmentalAlert: "environmental_alert",
        CommunityReport: "community_report",
        UserProfile: "user_profile",
        PersonalExposureProfile: "personal_exposure_profile",
    }
    for cls, tablename in expected.items():
        assert cls.__tablename__ == tablename


def test_model_metadata_registered():
    """All models must be registered on Base.metadata."""
    from backend.database import Base
    from backend.app.models import (
        DataSource,
        EnvironmentalObservation,
        Location,
        EnvironmentalAlert,
        CommunityReport,
        UserProfile,
        PersonalExposureProfile,
    )
    metadata_tables = set(Base.metadata.tables.keys())
    expected_tables = {
        "data_source",
        "location",
        "environmental_observation",
        "environmental_alert",
        "community_report",
        "user_profile",
        "personal_exposure_profile",
    }
    assert expected_tables.issubset(metadata_tables)


def test_column_types():
    """Verify key column types exist on each model."""
    from backend.app.models import DataSource, Location, UserProfile

    # DataSource
    assert "name" in DataSource.__table__.columns
    assert "provider" in DataSource.__table__.columns
    assert "is_active" in DataSource.__table__.columns

    # Location
    assert "name" in Location.__table__.columns
    assert "latitude" in Location.__table__.columns
    assert "longitude" in Location.__table__.columns
    assert "geom" in Location.__table__.columns

    # UserProfile
    assert "email" in UserProfile.__table__.columns


def test_primary_keys_and_uniqueness():
    """Verify PKs and uniqueness constraints."""
    from backend.app.models import DataSource, Location, UserProfile

    # DataSource: name is unique
    for col in DataSource.__table__.columns:
        if col.name == "name":
            assert col.unique is True

    # UserProfile: email is unique
    for col in UserProfile.__table__.columns:
        if col.name == "email":
            assert col.unique is True


def test_foreign_keys_exist():
    """Verify foreign key constraints exist where required."""
    from backend.app.models import (
        EnvironmentalObservation,
        EnvironmentalAlert,
        CommunityReport,
        UserProfile,
        PersonalExposureProfile,
    )
    fk_count = 0

    # EnvironmentalObservation has FKs to data_source and location
    assert len(list(EnvironmentalObservation.__table__.foreign_keys)) >= 2

    # EnvironmentalAlert has FK to location
    assert len(list(EnvironmentalAlert.__table__.foreign_keys)) >= 1

    # PersonalExposureProfile has FKs to user_profile and location
    assert len(list(PersonalExposureProfile.__table__.foreign_keys)) >= 2


def test_config_has_required_fields():
    """Configuration must have the required fields set."""
    from backend.config import settings
    assert settings.database_url is not None
    assert settings.environment in {"development", "production"}
    assert settings.api_v1_prefix == "/api/v1"


def test_alembic_migration_exists():
    """Alembic must have at least one migration file."""
    import os

    migration_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    if os.path.exists(migration_dir):
        migrations = [
            f for f in os.listdir(migration_dir) if f.endswith(".py") and f != "__init__.py"
        ]
        assert len(migrations) >= 1


def test_env_var_available():
    """Database URL must be configured."""
    from backend.config import settings
    assert settings.database_url is not None
    assert "ecopulse_db" in settings.database_url


def test_migration_has_postgis_extension():
    """Migration file must create the PostGIS extension."""
    import os

    migration_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    migration_file = os.path.join(migration_dir, "1a2b3c4d5e6f_initial_schema.py")
    assert os.path.exists(migration_file), "Migration file missing"
    with open(migration_file, "r") as f:
        content = f.read()
    assert "CREATE EXTENSION IF NOT EXISTS postgis" in content


def test_migration_has_all_tables():
    """Migration file must create all 7 tables."""
    import os
    import re

    migration_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    migration_file = os.path.join(migration_dir, "1a2b3c4d5e6f_initial_schema.py")
    with open(migration_file, "r") as f:
        content = f.read()

    # Each table must appear as an argument to op.create_table
    create_table_blocks = re.findall(r'op\.create_table\(\s*"([^"]+)"', content)
    expected_tables = [
        "data_source",
        "location",
        "environmental_observation",
        "environmental_alert",
        "community_report",
        "user_profile",
        "personal_exposure_profile",
    ]
    for table in expected_tables:
        assert table in create_table_blocks, f"Table {table} not created in migration"


def test_migration_has_gist_indexes():
    """Migration file must create GiST indexes on geography columns."""
    import os

    migration_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic",
        "versions",
    )
    migration_file = os.path.join(migration_dir, "1a2b3c4d5e6f_initial_schema.py")
    with open(migration_file, "r") as f:
        content = f.read()

    assert 'idx_location_geom' in content
    assert 'postgresql_using="gist"' in content
    assert 'idx_community_report_geom' in content


def test_migration_matches_database():
    """If database is reachable, verify migration version and table set match."""
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.exc import SQLAlchemyError
        from backend.config import settings
    except Exception:
        return  # database dependencies not importable in offline mode

    try:
        engine = create_engine(settings.database_url)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version_num FROM alembic_version"))
            row = result.fetchone()

            result = conn.execute(text("""
                SELECT tablename FROM pg_tables WHERE schemaname='public'
                AND tablename NOT IN ('alembic_version', 'spatial_ref_sys')
                ORDER BY tablename
            """))
            tables = sorted([r[0] for r in result.fetchall()])
    except SQLAlchemyError:
        # Database not reachable - skip gracefully
        return

    assert row is not None, "No alembic_version row"
    assert row[0] == "7c3a9b2e1f04", f"Expected head 7c3a9b2e1f04, got {row[0]}"

    expected = sorted([
        "cell_risk_result", "csi_result", "recommendation_log",
        "data_source", "location", "environmental_observation",
        "environmental_alert", "community_report", "user_profile",
        "personal_exposure_profile",
        "simulation_scenario", "simulation_intervention",
        "simulation_run", "simulation_cell_result",
    ])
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