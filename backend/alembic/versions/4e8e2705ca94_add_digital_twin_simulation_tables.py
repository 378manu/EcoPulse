"""add_digital_twin_simulation_tables

Revision ID: 4e8e2705ca94
Revises: b7f2c9a1d4e8
Create Date: 2026-12-04 11:02:15.154504

Creates the four Digital Twin simulation tables strictly isolated from
existing environmental observation tables:
    - simulation_scenario
    - simulation_intervention
    - simulation_run
    - simulation_cell_result
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4e8e2705ca94'
down_revision: Union[str, Sequence[str], None] = 'b7f2c9a1d4e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

scenario_status_enum = postgresql.ENUM(
    'DRAFT', 'ACTIVE', 'ARCHIVED',
    name='simulation_scenario_status',
    create_type=False,
)
intervention_type_enum = postgresql.ENUM(
    'TREE_CANOPY', 'COOL_PAVEMENT', 'TRAFFIC_REDUCTION',
    name='simulation_intervention_type',
    create_type=False,
)
readiness_state_enum = postgresql.ENUM(
    'BASELINE_AVAILABLE', 'PARTIAL_BASELINE', 'NO_BASELINE',
    name='baseline_readiness_state',
    create_type=False,
)


def upgrade() -> None:
    """Upgrade schema with Digital Twin simulation tables only."""
    bind = op.get_bind()
    scenario_status_enum.create(bind, checkfirst=True)
    intervention_type_enum.create(bind, checkfirst=True)
    readiness_state_enum.create(bind, checkfirst=True)

    op.create_table(
        'simulation_scenario',
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('city', sa.String(length=150), nullable=False),
        sa.Column('h3_resolution', sa.Integer(), nullable=False),
        sa.Column('target_h3_cells', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', scenario_status_enum, nullable=False),
        sa.Column('user_profile_id', sa.UUID(), nullable=True),
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_profile_id'], ['user_profile.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_simulation_scenario_city_status', 'simulation_scenario', ['city', 'status'], unique=False)
    op.create_index('ix_simulation_scenario_user_profile_id', 'simulation_scenario', ['user_profile_id'], unique=False)

    op.create_table(
        'simulation_intervention',
        sa.Column('scenario_id', sa.UUID(), nullable=False),
        sa.Column('intervention_type', intervention_type_enum, nullable=False),
        sa.Column('intensity_pct', sa.Double(), nullable=False),
        sa.Column('parameters', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['scenario_id'], ['simulation_scenario.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_simulation_intervention_scenario_id', 'simulation_intervention', ['scenario_id'], unique=False)

    op.create_table(
        'simulation_run',
        sa.Column('scenario_id', sa.UUID(), nullable=False),
        sa.Column('executed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('methodology_version', sa.String(length=32), nullable=False),
        sa.Column('coefficients_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('interventions_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('thresholds_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('h3_resolution', sa.Integer(), nullable=False),
        sa.Column('target_h3_cells', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('include_neighbours_k', sa.Integer(), nullable=False),
        sa.Column('baseline_hours_back', sa.Integer(), nullable=True),
        sa.Column('baseline_window_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('baseline_window_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('air_threshold_set', sa.String(length=20), nullable=False),
        sa.Column('air_scoring_method', sa.String(length=20), nullable=False),
        sa.Column('readiness_state', readiness_state_enum, nullable=False),
        sa.Column('summary_metrics', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['scenario_id'], ['simulation_scenario.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_simulation_run_executed_at', 'simulation_run', ['executed_at'], unique=False)
    op.create_index('ix_simulation_run_scenario_id', 'simulation_run', ['scenario_id'], unique=False)

    op.create_table(
        'simulation_cell_result',
        sa.Column('run_id', sa.UUID(), nullable=False),
        sa.Column('h3_index', sa.String(length=32), nullable=False),
        sa.Column('resolution', sa.Integer(), nullable=False),
        sa.Column('readiness_state', readiness_state_enum, nullable=False),
        sa.Column('missing_reason', sa.String(length=500), nullable=True),
        sa.Column('data_classification', sa.String(length=32), nullable=False),
        sa.Column('baseline_parameters', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('simulated_parameters', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('baseline_risk', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('simulated_risk', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('risk_delta', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['simulation_run.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('run_id', 'h3_index', name='uq_simulation_cell_result_run_h3'),
    )
    op.create_index('ix_simulation_cell_result_h3_index', 'simulation_cell_result', ['h3_index'], unique=False)
    op.create_index('ix_simulation_cell_result_run_id', 'simulation_cell_result', ['run_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema by removing only Digital Twin simulation tables."""
    op.drop_index('ix_simulation_cell_result_run_id', table_name='simulation_cell_result')
    op.drop_index('ix_simulation_cell_result_h3_index', table_name='simulation_cell_result')
    op.drop_table('simulation_cell_result')

    op.drop_index('ix_simulation_run_scenario_id', table_name='simulation_run')
    op.drop_index('ix_simulation_run_executed_at', table_name='simulation_run')
    op.drop_table('simulation_run')

    op.drop_index('ix_simulation_intervention_scenario_id', table_name='simulation_intervention')
    op.drop_table('simulation_intervention')

    op.drop_index('ix_simulation_scenario_user_profile_id', table_name='simulation_scenario')
    op.drop_index('ix_simulation_scenario_city_status', table_name='simulation_scenario')
    op.drop_table('simulation_scenario')

    bind = op.get_bind()
    readiness_state_enum.drop(bind, checkfirst=True)
    intervention_type_enum.drop(bind, checkfirst=True)
    scenario_status_enum.drop(bind, checkfirst=True)
