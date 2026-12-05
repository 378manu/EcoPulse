"""add_snapshot_fields_to_observations

Revision ID: f1a2b3c4d5e6
Revises: d4f8a2c1e6b9
Create Date: 2026-12-06 02:35:00.000000

Allows storing NULL ``measured_value`` for missing provider fields (never zero),
adds snapshot traceability columns (``h3_cell``, ``collected_at``,
``measurement_type``) to ``environmental_observation``, and adds a unique
constraint on ``(location_id, parameter_name, collected_at)``.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "d4f8a2c1e6b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Make measured_value nullable and add snapshot columns & unique key."""
    op.alter_column(
        "environmental_observation",
        "measured_value",
        existing_type=sa.Float(),
        nullable=True,
    )
    op.add_column(
        "environmental_observation",
        sa.Column("h3_cell", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "environmental_observation",
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "environmental_observation",
        sa.Column("measurement_type", sa.String(length=20), nullable=True),
    )
    op.create_index(
        "ix_env_obs_collected_at",
        "environmental_observation",
        ["collected_at"],
    )
    op.create_index(
        "ix_env_obs_h3_cell",
        "environmental_observation",
        ["h3_cell"],
    )
    op.create_unique_constraint(
        "uq_env_obs_location_param_collected",
        "environmental_observation",
        ["location_id", "parameter_name", "collected_at"],
    )


def downgrade() -> None:
    """Revert snapshot columns and nullable measured_value."""
    op.drop_constraint(
        "uq_env_obs_location_param_collected",
        "environmental_observation",
        type_="unique",
    )
    op.drop_index("ix_env_obs_h3_cell", table_name="environmental_observation")
    op.drop_index("ix_env_obs_collected_at", table_name="environmental_observation")
    op.drop_column("environmental_observation", "measurement_type")
    op.drop_column("environmental_observation", "collected_at")
    op.drop_column("environmental_observation", "h3_cell")
    op.alter_column(
        "environmental_observation",
        "measured_value",
        existing_type=sa.Float(),
        nullable=False,
    )
