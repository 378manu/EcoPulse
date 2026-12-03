"""Create EcoPulse schema directly (bypasses Alembic)."""
from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')

DDL = [
    # --- data_source ---
    """
    CREATE TABLE IF NOT EXISTS data_source (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        name VARCHAR(200) NOT NULL,
        provider VARCHAR(150) NOT NULL,
        source_type VARCHAR(50) NOT NULL,
        api_source_url VARCHAR(500),
        data_licence VARCHAR(200),
        is_active BOOLEAN NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id),
        CONSTRAINT uq_data_source_name UNIQUE (name)
    )
    """,
    # --- location ---
    """
    CREATE TABLE IF NOT EXISTS location (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        name VARCHAR(200) NOT NULL,
        latitude DOUBLE PRECISION,
        longitude DOUBLE PRECISION,
        location_type VARCHAR(50) NOT NULL,
        city VARCHAR(150),
        region VARCHAR(150),
        geom GEOGRAPHY(POINT, 4326),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_location_geom ON location USING GIST (geom)",
    # --- environmental_alert ---
    """
    CREATE TABLE IF NOT EXISTS environmental_alert (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        location_id UUID NOT NULL,
        category VARCHAR(50) NOT NULL,
        severity VARCHAR(20) NOT NULL,
        description TEXT NOT NULL,
        status VARCHAR(20) NOT NULL,
        start_ts TIMESTAMPTZ NOT NULL,
        end_ts TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id),
        CONSTRAINT fk_alert_location FOREIGN KEY (location_id) REFERENCES location(id) ON DELETE RESTRICT
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_alert_location_status ON environmental_alert (location_id, status)",
    "CREATE INDEX IF NOT EXISTS ix_alert_category_ts ON environmental_alert (category, start_ts)",
    # --- environmental_observation ---
    """
    CREATE TABLE IF NOT EXISTS environmental_observation (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        data_source_id UUID NOT NULL,
        location_id UUID NOT NULL,
        parameter_name VARCHAR(50) NOT NULL,
        measured_value DOUBLE PRECISION NOT NULL,
        unit VARCHAR(20) NOT NULL,
        observation_ts TIMESTAMPTZ NOT NULL,
        quality_status VARCHAR(20) NOT NULL,
        additional_metadata JSONB,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id),
        CONSTRAINT fk_obs_data_source FOREIGN KEY (data_source_id) REFERENCES data_source(id) ON DELETE RESTRICT,
        CONSTRAINT fk_obs_location FOREIGN KEY (location_id) REFERENCES location(id) ON DELETE RESTRICT
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_env_obs_location_ts ON environmental_observation (location_id, observation_ts)",
    "CREATE INDEX IF NOT EXISTS ix_env_obs_parameter_ts ON environmental_observation (parameter_name, observation_ts)",
    # --- community_report ---
    """
    CREATE TABLE IF NOT EXISTS community_report (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        latitude DOUBLE PRECISION,
        longitude DOUBLE PRECISION,
        category VARCHAR(50) NOT NULL,
        description TEXT NOT NULL,
        report_ts TIMESTAMPTZ NOT NULL,
        geom GEOGRAPHY(POINT, 4326),
        evidence_url VARCHAR(500),
        verification_status VARCHAR(20) NOT NULL,
        moderation_status VARCHAR(20) NOT NULL,
        additional_metadata JSONB,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_community_report_geom ON community_report USING GIST (geom)",
    "CREATE INDEX IF NOT EXISTS ix_community_report_category ON community_report (category)",
    "CREATE INDEX IF NOT EXISTS ix_community_report_verification ON community_report (verification_status)",
    # --- user_profile ---
    """
    CREATE TABLE IF NOT EXISTS user_profile (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        display_name VARCHAR(200) NOT NULL,
        email VARCHAR(150) NOT NULL,
        preferred_location_id UUID,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id),
        CONSTRAINT uq_user_profile_email UNIQUE (email),
        CONSTRAINT fk_user_profile_location FOREIGN KEY (preferred_location_id) REFERENCES location(id) ON DELETE SET NULL
    )
    """,
    # --- personal_exposure_profile ---
    """
    CREATE TABLE IF NOT EXISTS personal_exposure_profile (
        id UUID NOT NULL DEFAULT gen_random_uuid(),
        user_profile_id UUID NOT NULL,
        location_id UUID NOT NULL,
        label VARCHAR(20) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (id),
        CONSTRAINT fk_exposure_user FOREIGN KEY (user_profile_id) REFERENCES user_profile(id) ON DELETE RESTRICT,
        CONSTRAINT fk_exposure_location FOREIGN KEY (location_id) REFERENCES location(id) ON DELETE RESTRICT
    )
    """,
]

with engine.connect() as conn:
    # Create PostGIS extension
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis SCHEMA public"))
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto SCHEMA public"))

    # Create all tables and indexes
    for ddl in DDL:
        conn.execute(text(ddl))
        print(f"OK: {ddl[:80].strip()}...")

    # Mark alembic version as head (so future migrations start from here)
    conn.execute(text("DELETE FROM alembic_version"))
    conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('1a2b3c4d5e6f')"))

    conn.commit()
    print("\nSchema created successfully!")
    print("Alembic marked at: 1a2b3c4d5e6f (initial_schema)")