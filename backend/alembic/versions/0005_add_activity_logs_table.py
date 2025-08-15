"""Add activity logs table

Revision ID: 0005
Revises: 0004
Create Date: 2024-12-19 11:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    """Add activity logs table."""
    
    # Create activity_type enum
    activity_type_enum = postgresql.ENUM(
        'UPLOAD', 'RESUME_UPDATE', 'RESUME_DELETE',
        'JOB_SEARCH', 'JOB_APPLY', 'JOB_SAVE',
        'APPLICATION', 'APPLICATION_SUCCESS', 'APPLICATION_FAILED',
        'SCHEDULER', 'SCHEDULER_START', 'SCHEDULER_PAUSE', 'SCHEDULER_RESUME', 'SCHEDULER_RUN',
        'EXPORT', 'EXPORT_CSV', 'EXPORT_PDF',
        'LOGIN', 'LOGOUT', 'REGISTER',
        'PROFILE_UPDATE', 'SETTINGS_UPDATE',
        'ERROR', 'WARNING', 'INFO',
        name='activitytype'
    )
    activity_type_enum.create(op.get_bind())
    
    # Create priority enum
    priority_enum = postgresql.ENUM(
        'LOW', 'MEDIUM', 'HIGH', 'CRITICAL',
        name='activitypriority'
    )
    priority_enum.create(op.get_bind())
    
    # Create user_activity_logs table
    op.create_table(
        'user_activity_logs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('activity_type', activity_type_enum, nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=False),
        sa.Column('priority', priority_enum, nullable=False, default='MEDIUM'),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('tags', postgresql.ARRAY(sa.String()), nullable=False, default=[]),
        sa.Column('metadata', sa.JSON(), nullable=False, default={}),
        sa.Column('resource_type', sa.String(length=100), nullable=True),
        sa.Column('resource_id', sa.String(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.String(length=500), nullable=True),
        sa.Column('session_id', sa.String(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, default='completed'),
        sa.Column('success', sa.Boolean(), nullable=False, default=True),
        sa.Column('error_message', sa.String(length=1000), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for performance
    op.create_index('ix_user_activity_logs_user_id', 'user_activity_logs', ['user_id'])
    op.create_index('ix_user_activity_logs_activity_type', 'user_activity_logs', ['activity_type'])
    op.create_index('ix_user_activity_logs_priority', 'user_activity_logs', ['priority'])
    op.create_index('ix_user_activity_logs_category', 'user_activity_logs', ['category'])
    op.create_index('ix_user_activity_logs_resource_id', 'user_activity_logs', ['resource_id'])
    op.create_index('ix_user_activity_logs_session_id', 'user_activity_logs', ['session_id'])
    op.create_index('ix_user_activity_logs_status', 'user_activity_logs', ['status'])
    op.create_index('ix_user_activity_logs_success', 'user_activity_logs', ['success'])
    op.create_index('ix_user_activity_logs_timestamp', 'user_activity_logs', ['timestamp'])
    op.create_index('ix_user_activity_logs_created_at', 'user_activity_logs', ['created_at'])
    
    # Create composite indexes for common queries
    op.create_index('ix_user_activity_logs_user_timestamp', 'user_activity_logs', ['user_id', 'timestamp'])
    op.create_index('ix_user_activity_logs_type_timestamp', 'user_activity_logs', ['activity_type', 'timestamp'])
    op.create_index('ix_user_activity_logs_priority_timestamp', 'user_activity_logs', ['priority', 'timestamp'])
    op.create_index('ix_user_activity_logs_success_timestamp', 'user_activity_logs', ['success', 'timestamp'])
    op.create_index('ix_user_activity_logs_resource', 'user_activity_logs', ['resource_type', 'resource_id'])
    op.create_index('ix_user_activity_logs_category_timestamp', 'user_activity_logs', ['category', 'timestamp'])
    
    # Add foreign key constraint
    op.create_foreign_key(
        'fk_user_activity_logs_user_id',
        'user_activity_logs',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE'
    )


def downgrade():
    """Remove activity logs table."""
    
    # Drop foreign key constraint
    op.drop_constraint('fk_user_activity_logs_user_id', 'user_activity_logs', type_='foreignkey')
    
    # Drop composite indexes
    op.drop_index('ix_user_activity_logs_category_timestamp', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_resource', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_success_timestamp', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_priority_timestamp', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_type_timestamp', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_user_timestamp', 'user_activity_logs')
    
    # Drop individual indexes
    op.drop_index('ix_user_activity_logs_created_at', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_timestamp', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_success', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_status', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_session_id', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_resource_id', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_category', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_priority', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_activity_type', 'user_activity_logs')
    op.drop_index('ix_user_activity_logs_user_id', 'user_activity_logs')
    
    # Drop table
    op.drop_table('user_activity_logs')
    
    # Drop enums
    op.execute('DROP TYPE activitypriority')
    op.execute('DROP TYPE activitytype') 