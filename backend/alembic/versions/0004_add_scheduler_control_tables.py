"""Add scheduler control tables

Revision ID: 0004
Revises: 0003
Create Date: 2024-12-19 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    """Add scheduler control tables."""
    
    # Create user_scheduler_status table
    op.create_table(
        'user_scheduler_status',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('paused_by_user', sa.Boolean(), nullable=False, default=False),
        sa.Column('paused_by_admin', sa.Boolean(), nullable=False, default=False),
        sa.Column('preferred_search_hour', sa.Integer(), nullable=False, default=6),
        sa.Column('search_days', postgresql.ARRAY(sa.Integer()), nullable=False, default=[1,2,3,4,5]),
        sa.Column('timezone', sa.String(), nullable=False, default='UTC'),
        sa.Column('max_daily_applications', sa.Integer(), nullable=False, default=25),
        sa.Column('job_keywords', postgresql.ARRAY(sa.String()), nullable=False, default=[]),
        sa.Column('preferred_locations', postgresql.ARRAY(sa.String()), nullable=False, default=[]),
        sa.Column('enabled_platforms', postgresql.ARRAY(sa.String()), nullable=False, default=['linkedin']),
        sa.Column('next_run_at', sa.DateTime(), nullable=True),
        sa.Column('last_run_at', sa.DateTime(), nullable=True),
        sa.Column('total_runs', sa.Integer(), nullable=False, default=0),
        sa.Column('successful_runs', sa.Integer(), nullable=False, default=0),
        sa.Column('failed_runs', sa.Integer(), nullable=False, default=0),
        sa.Column('success_rate', sa.Float(), nullable=False, default=0.0),
        sa.Column('total_applications', sa.Integer(), nullable=False, default=0),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('last_error_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for user_scheduler_status
    op.create_index('ix_user_scheduler_status_user_id', 'user_scheduler_status', ['user_id'])
    op.create_index('ix_user_scheduler_status_status', 'user_scheduler_status', ['status'])
    op.create_index('ix_user_scheduler_status_enabled', 'user_scheduler_status', ['enabled'])
    op.create_index('ix_user_scheduler_status_next_run_at', 'user_scheduler_status', ['next_run_at'])
    op.create_index('ix_user_scheduler_status_created_at', 'user_scheduler_status', ['created_at'])
    
    # Add unique constraint for user_id
    op.create_unique_constraint('uq_user_scheduler_status_user_id', 'user_scheduler_status', ['user_id'])
    
    # Create scheduler_sessions table
    op.create_table(
        'scheduler_sessions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('session_type', sa.String(), nullable=False, default='scheduled'),
        sa.Column('started_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('job_results', sa.JSON(), nullable=False, default={}),
        sa.Column('metrics', sa.JSON(), nullable=False, default={}),
        sa.Column('platform_stats', sa.JSON(), nullable=False, default={}),
        sa.Column('search_parameters', sa.JSON(), nullable=False, default={}),
        sa.Column('error_info', sa.JSON(), nullable=False, default={}),
        sa.Column('task_id', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for scheduler_sessions
    op.create_index('ix_scheduler_sessions_user_id', 'scheduler_sessions', ['user_id'])
    op.create_index('ix_scheduler_sessions_status', 'scheduler_sessions', ['status'])
    op.create_index('ix_scheduler_sessions_session_type', 'scheduler_sessions', ['session_type'])
    op.create_index('ix_scheduler_sessions_started_at', 'scheduler_sessions', ['started_at'])
    op.create_index('ix_scheduler_sessions_task_id', 'scheduler_sessions', ['task_id'])
    op.create_index('ix_scheduler_sessions_created_at', 'scheduler_sessions', ['created_at'])
    
    # Add foreign key constraints
    op.create_foreign_key(
        'fk_user_scheduler_status_user_id',
        'user_scheduler_status',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE'
    )
    
    op.create_foreign_key(
        'fk_scheduler_sessions_user_id',
        'scheduler_sessions',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE'
    )


def downgrade():
    """Remove scheduler control tables."""
    
    # Drop foreign key constraints
    op.drop_constraint('fk_scheduler_sessions_user_id', 'scheduler_sessions', type_='foreignkey')
    op.drop_constraint('fk_user_scheduler_status_user_id', 'user_scheduler_status', type_='foreignkey')
    
    # Drop indexes for scheduler_sessions
    op.drop_index('ix_scheduler_sessions_created_at', 'scheduler_sessions')
    op.drop_index('ix_scheduler_sessions_task_id', 'scheduler_sessions')
    op.drop_index('ix_scheduler_sessions_started_at', 'scheduler_sessions')
    op.drop_index('ix_scheduler_sessions_session_type', 'scheduler_sessions')
    op.drop_index('ix_scheduler_sessions_status', 'scheduler_sessions')
    op.drop_index('ix_scheduler_sessions_user_id', 'scheduler_sessions')
    
    # Drop indexes for user_scheduler_status
    op.drop_index('ix_user_scheduler_status_created_at', 'user_scheduler_status')
    op.drop_index('ix_user_scheduler_status_next_run_at', 'user_scheduler_status')
    op.drop_index('ix_user_scheduler_status_enabled', 'user_scheduler_status')
    op.drop_index('ix_user_scheduler_status_status', 'user_scheduler_status')
    op.drop_index('ix_user_scheduler_status_user_id', 'user_scheduler_status')
    
    # Drop unique constraint
    op.drop_constraint('uq_user_scheduler_status_user_id', 'user_scheduler_status', type_='unique')
    
    # Drop tables
    op.drop_table('scheduler_sessions')
    op.drop_table('user_scheduler_status') 