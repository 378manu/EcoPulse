"""drop_unused_out_of_scope_tables

Revision ID: 9e4b1c8d2a10
Revises: 7c3a9b2e1f04
Create Date: 2026-12-05 13:02:00.000000

Drops database tables belonging to removed/out-of-scope features:
- Feature 2 / user profiles: personal_exposure_profile, user_profile
- Unused Phase 3 tables: environmental_alert, community_report
- Phase 6 Digital Twin simulation: simulation_cell_result, simulation_run,
  simulation_intervention, simulation_scenario

Existing migration files remain untouched.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "9e4b1c8d2a10"
down_revision: Union[str, Sequence[str], None] = "7c3a9b2e1f04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DROP TABLE IF EXISTS simulation_cell_result CASCADE")
    op.execute("DROP TABLE IF EXISTS simulation_run CASCADE")
    op.execute("DROP TABLE IF EXISTS simulation_intervention CASCADE")
    op.execute("DROP TABLE IF EXISTS simulation_scenario CASCADE")
    op.execute("DROP TABLE IF EXISTS personal_exposure_profile CASCADE")
    op.execute("DROP TABLE IF EXISTS user_profile CASCADE")
    op.execute("DROP TABLE IF EXISTS environmental_alert CASCADE")
    op.execute("DROP TABLE IF EXISTS community_report CASCADE")

    for enum_name in (
        "simulation_scenario_status",
        "simulation_intervention_type",
        "baseline_readiness_state",
        "exposure_profile_label",
        "alert_category",
        "alert_severity",
        "alert_status",
        "report_category",
        "report_verification_status",
        "report_moderation_status",
    ):
        op.execute(sa.text(f"DROP TYPE IF EXISTS {enum_name}"))


def downgrade() -> None:
    raise NotImplementedError(
        "Downgrade across dropped out-of-scope tables is intentionally unsupported."
    )
