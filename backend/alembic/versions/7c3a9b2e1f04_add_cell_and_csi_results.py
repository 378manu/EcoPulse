"""add_cell_and_csi_results

Revision ID: 7c3a9b2e1f04
Revises: 4e8e2705ca94
Create Date: 2026-12-05 12:12:00.000000

Adds minimal tables for H3 cell risk snapshots, CSI prototype results (with
methodology_version), and optional deterministic recommendation logs.
"""

from typing import Sequence, Union

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "7c3a9b2e1f04"
down_revision: Union[str, Sequence[str], None] = "4e8e2705ca94"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cell_risk_result",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("h3_index", sa.String(length=20), nullable=False),
        sa.Column("resolution", sa.Integer(), nullable=False),
        sa.Column("centre_lat", sa.Double(), nullable=False),
        sa.Column("centre_lng", sa.Double(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.types.Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                from_text="ST_GeogFromText",
                name="geography",
                spatial_index=False,
            ),
            nullable=True,
        ),
        sa.Column("air_score", sa.Double(), nullable=True),
        sa.Column("heat_score", sa.Double(), nullable=True),
        sa.Column("readiness_status", sa.String(length=32), nullable=False),
        sa.Column("sources", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_reasons", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("parameters_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cell_risk_h3_computed", "cell_risk_result", ["h3_index", "computed_at"], unique=False)
    op.create_index(
        "idx_cell_risk_result_geom",
        "cell_risk_result",
        ["geom"],
        unique=False,
        postgresql_using="gist",
    )

    op.create_table(
        "csi_result",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cell_risk_result_id", sa.UUID(), nullable=True),
        sa.Column("h3_index", sa.String(length=20), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("csi_score", sa.Double(), nullable=True),
        sa.Column("air_component", sa.Double(), nullable=True),
        sa.Column("heat_component", sa.Double(), nullable=True),
        sa.Column("category", sa.String(length=32), nullable=True),
        sa.Column("valid", sa.Boolean(), nullable=False),
        sa.Column("methodology_version", sa.String(length=64), nullable=False),
        sa.Column("disclaimer_label", sa.String(length=255), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cell_risk_result_id"], ["cell_risk_result.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_csi_result_h3_computed", "csi_result", ["h3_index", "computed_at"], unique=False)
    op.create_index("ix_csi_result_version", "csi_result", ["methodology_version"], unique=False)

    op.create_table(
        "recommendation_log",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("h3_index", sa.String(length=20), nullable=True),
        sa.Column("csi_result_id", sa.UUID(), nullable=True),
        sa.Column("config_version", sa.String(length=64), nullable=False),
        sa.Column("rules_triggered", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["csi_result_id"], ["csi_result.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rec_log_h3_created", "recommendation_log", ["h3_index", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_rec_log_h3_created", table_name="recommendation_log")
    op.drop_table("recommendation_log")
    op.drop_index("ix_csi_result_version", table_name="csi_result")
    op.drop_index("ix_csi_result_h3_computed", table_name="csi_result")
    op.drop_table("csi_result")
    op.drop_index("idx_cell_risk_result_geom", table_name="cell_risk_result", postgresql_using="gist")
    op.drop_index("ix_cell_risk_h3_computed", table_name="cell_risk_result")
    op.drop_table("cell_risk_result")
