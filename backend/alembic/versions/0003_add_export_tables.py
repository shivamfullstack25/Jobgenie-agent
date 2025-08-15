"""Add export_requests table for data export functionality

Revision ID: 0003_add_export_tables
Revises: 0002_add_user_resumes
Create Date: 2024-01-16 10:30:00.000000

"""
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers, used by Alembic.
revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create export_requests table and related indexes."""
    
    # Create export_requests table
    op.create_table('export_requests',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('export_type', sa.String(), nullable=False),
        sa.Column('export_format', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('filters', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('options', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('filename', sa.String(), nullable=True),
        sa.Column('file_path', sa.String(), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('download_url', sa.String(), nullable=True),
        sa.Column('requested_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('downloaded_at', sa.DateTime(), nullable=True),
        sa.Column('error_message', sa.String(), nullable=True),
        sa.Column('error_details', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('record_count', sa.Integer(), nullable=True),
        sa.Column('processing_time_seconds', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    )
    
    # Create indexes for better performance
    op.create_index('idx_export_requests_user_id', 'export_requests', ['user_id'])
    op.create_index('idx_export_requests_status', 'export_requests', ['status'])
    op.create_index('idx_export_requests_export_type', 'export_requests', ['export_type'])
    op.create_index('idx_export_requests_requested_at', 'export_requests', ['requested_at'])
    op.create_index('idx_export_requests_expires_at', 'export_requests', ['expires_at'])
    
    # Create composite indexes for common queries
    op.create_index('idx_export_requests_user_status', 'export_requests', ['user_id', 'status'])
    op.create_index('idx_export_requests_user_type', 'export_requests', ['user_id', 'export_type'])


def downgrade() -> None:
    """Drop export_requests table and related indexes."""
    
    # Drop indexes
    op.drop_index('idx_export_requests_user_type', table_name='export_requests')
    op.drop_index('idx_export_requests_user_status', table_name='export_requests')
    op.drop_index('idx_export_requests_expires_at', table_name='export_requests')
    op.drop_index('idx_export_requests_requested_at', table_name='export_requests')
    op.drop_index('idx_export_requests_export_type', table_name='export_requests')
    op.drop_index('idx_export_requests_status', table_name='export_requests')
    op.drop_index('idx_export_requests_user_id', table_name='export_requests')
    
    # Drop table
    op.drop_table('export_requests') 