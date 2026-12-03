"""initial_schema

Revision ID: 1a2b3c4d5e6f
Revises: None
Create Date: 2026-12-03 16:15:00.000000

Creates the complete EcoPulse database schema with PostGIS support.

Tables:
    - data_source
    - location
    - environmental_observation
    - environmental_alert
    - community_report
    - user_profile
    - personal_exposure_profile
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import geoalchemy2
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "1a2b3c4d5e6f"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Ensure PostGIS extension exists (idempotent)
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis SCHEMA public")

    # --- data_source ---
    op.create_table(
        "data_source",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("provider", sa.String(length=150), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("api_source_url", sa.String(length=500), nullable=True),
        sa.Column("data_licence", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_data_source_name"),
    )

    # --- location ---
    op.create_table(
        "location",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("location_type", sa.String(length=50), nullable=False),
        sa.Column("city", sa.String(length=150), nullable=True),
        sa.Column("region", sa.String(length=150), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.types.Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_location_geom",
        "location",
        ["geom"],
        unique=False,
        postgresql_using="gist",
    )

    # --- environmental_alert ---
    op.create_table(
        "environmental_alert",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("location_id", sa.UUID(), nullable=False),
        sa.Column(
            "category",
            sa.Enum(
                "AIR_QUALITY",
                "WATER_QUALITY",
                "NOISE",
                "HEAT_WAVE",
                "COLD_WAVE",
                "POLLEN",
                "OTHER",
                name="alert_category",
            ),
            nullable=False,
        ),
        sa.Column(
            "severity",
            sa.Enum("LOW", "MODERATE", "HIGH", "CRITICAL", name="alert_severity"),
            nullable=False,
        ),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "RESOLVED", "EXPIRED", "CANCELLED", name="alert_status"),
            nullable=False,
        ),
        sa.Column("start_ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_ts", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["location.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_alert_location_status",
        "environmental_alert",
        ["location_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_alert_category_ts",
        "environmental_alert",
        ["category", "start_ts"],
        unique=False,
    )

    # --- environmental_observation ---
    op.create_table(
        "environmental_observation",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column("location_id", sa.UUID(), nullable=False),
        sa.Column("parameter_name", sa.String(length=50), nullable=False),
        sa.Column("measured_value", sa.Double(), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("observation_ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "quality_status",
            sa.Enum("RAW", "VALIDATED", "REJECTED", name="observation_quality"),
            nullable=False,
        ),
        sa.Column(
            "additional_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["data_source_id"], ["data_source.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["location_id"], ["location.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_env_obs_location_ts",
        "environmental_observation",
        ["location_id", "observation_ts"],
        unique=False,
    )
    op.create_index(
        "ix_env_obs_parameter_ts",
        "environmental_observation",
        ["parameter_name", "observation_ts"],
        unique=False,
    )

    # --- community_report ---
    op.create_table(
        "community_report",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column(
            "category",
            sa.Enum("OBSERVATION", "PHOTO", "WEATHER_EVENT", "OTHER", name="report_category"),
            nullable=False,
        ),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("report_ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column("evidence_url", sa.String(length=500), nullable=True),
        sa.Column(
            "verification_status",
            sa.Enum("PENDING", "VERIFIED", "REJECTED", name="report_verification_status"),
            nullable=False,
        ),
        sa.Column(
            "moderation_status",
            sa.Enum("PENDING", "APPROVED", "REJECTED", name="report_moderation_status"),
            nullable=False,
        ),
        sa.Column(
            "additional_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_community_report_geom",
        "community_report",
        ["geom"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        "ix_community_report_category",
        "community_report",
        ["category"],
        unique=False,
    )
    op.create_index(
        "ix_community_report_verification",
        "community_report",
        ["verification_status"],
        unique=False,
    )

    # --- user_profile ---
    op.create_table(
        "user_profile",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False),
        sa.Column("preferred_location_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["preferred_location_id"], ["location.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_user_profile_email"),
    )

    # --- personal_exposure_profile ---
    op.create_table(
        "personal_exposure_profile",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_profile_id", sa.UUID(), nullable=False),
        sa.Column("location_id", sa.UUID(), nullable=False),
        sa.Column(
            "label",
            sa.Enum("HOME", "WORK", "COLLEGE", "GYM", "OTHER", name="exposure_profile_label"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["location.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profile.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("personal_exposure_profile")
    op.drop_table("user_profile")
    op.drop_index("ix_env_obs_parameter_ts", table_name="environmental_observation")
    op.drop_index("ix_env_obs_location_ts", table_name="environmental_observation")
    op.drop_table("environmental_observation")
    op.drop_index("ix_alert_location_status", table_name="environmental_alert")
    op.drop_index("ix_alert_category_ts", table_name="environmental_alert")
    op.drop_table("environmental_alert")
    op.drop_index("idx_location_geom", table_name="location", postgresql_using="gist")
    op.drop_table("location")
    op.drop_index("ix_community_report_verification", table_name="community_report")
    op.drop_index("ix_community_report_category", table_name="community_report")
    op.drop_index("idx_community_report_geom", table_name="community_report", postgresql_using="gist")
    op.drop_table("community_report")
    op.drop_table("data_source")