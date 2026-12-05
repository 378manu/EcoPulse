"""add_user_profiles_table

Revision ID: d4f8a2c1e6b9
Revises: 9e4b1c8d2a10
Create Date: 2026-12-05 18:20:00.000000

Creates ``user_profiles`` table for Feature 2 (Personal Environmental Profile).
All fields are optional; sensitive columns hold encrypted text and require
explicit ``sensitive_data_consent``.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d4f8a2c1e6b9"
down_revision: Union[str, Sequence[str], None] = "9e4b1c8d2a10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("nickname", sa.String(length=80), nullable=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("age_group", sa.String(length=32), nullable=True),
        sa.Column("outdoor_activity_level", sa.String(length=32), nullable=True),
        sa.Column("outdoor_time_band", sa.String(length=32), nullable=True),
        sa.Column("travel_mode", sa.String(length=32), nullable=True),
        sa.Column("health_conditions", sa.Text(), nullable=True),
        sa.Column("environmental_sensitivities", sa.Text(), nullable=True),
        sa.Column("reported_symptoms", sa.Text(), nullable=True),
        sa.Column("medications", sa.Text(), nullable=True),
        sa.Column(
            "sensitive_data_consent",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "age IS NULL OR (age >= 0 AND age <= 120)",
            name="ck_user_profiles_age_range",
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("user_profiles")
