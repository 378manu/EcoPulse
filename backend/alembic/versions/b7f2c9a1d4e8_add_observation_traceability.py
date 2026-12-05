"""Add original_unit and retrieval_ts to environmental_observation

Revision ID: b7f2c9a1d4e8
Revises: 1a2b3c4d5e6f
Create Date: 2026-12-03

Adds ingestion traceability columns:
- original_unit: original unit reported by the provider (nullable)
- retrieval_ts: when the observation was retrieved from the provider (default now())
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b7f2c9a1d4e8"
down_revision: Union[str, Sequence[str], None] = "1a2b3c4d5e6f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add columns to environmental_observation."""
    with op.batch_alter_table("environmental_observation") as batch_op:
        batch_op.add_column(
            sa.Column("original_unit", sa.String(length=20), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "retrieval_ts",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            )
        )


def downgrade() -> None:
    """Remove the added columns."""
    with op.batch_alter_table("environmental_observation") as batch_op:
        batch_op.drop_column("retrieval_ts")
        batch_op.drop_column("original_unit")