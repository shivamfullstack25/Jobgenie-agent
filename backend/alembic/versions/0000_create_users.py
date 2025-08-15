"""Create users table

Revision ID: 0000_create_users
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers, used by Alembic.
revision = '0000_create_users'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create users table."""
    
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('is_admin', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        
        # Profile and personalization fields
        sa.Column('first_name', sa.String(length=50), nullable=True),
        sa.Column('last_name', sa.String(length=50), nullable=True),
        sa.Column('display_name', sa.String(length=100), nullable=True),
        sa.Column('bio', sa.String(length=500), nullable=True),
        sa.Column('avatar_url', sa.String(length=500), nullable=True),
        sa.Column('avatar_filename', sa.String(length=255), nullable=True),
        
        # Job search preferences
        sa.Column('job_preferences', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('preferred_locations', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('preferred_job_types', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('preferred_industries', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('salary_expectations', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('skills', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        
        # Contact and social information
        sa.Column('phone_number', sa.String(length=20), nullable=True),
        sa.Column('linkedin_url', sa.String(length=500), nullable=True),
        sa.Column('github_url', sa.String(length=500), nullable=True),
        sa.Column('portfolio_url', sa.String(length=500), nullable=True),
        
        # Profile completion and status
        sa.Column('profile_completed', sa.Boolean(), nullable=False, default=False),
        sa.Column('profile_completion_percentage', sa.Integer(), nullable=False, default=0),
        
        # Preferences and settings
        sa.Column('notification_preferences', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('privacy_settings', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        
        # Professional information
        sa.Column('current_position', sa.String(length=100), nullable=True),
        sa.Column('current_company', sa.String(length=100), nullable=True),
        sa.Column('years_of_experience', sa.Integer(), nullable=True),
        sa.Column('education_level', sa.String(length=50), nullable=True),
        
        # Profile activity tracking
        sa.Column('profile_last_updated', sa.DateTime(timezone=True), nullable=True),
        sa.Column('avatar_last_updated', sa.DateTime(timezone=True), nullable=True),
        
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for performance
    op.create_index('idx_users_username', 'users', ['username'], unique=True)
    op.create_index('idx_users_email', 'users', ['email'], unique=True)
    op.create_index('idx_users_is_active', 'users', ['is_active'])
    op.create_index('idx_users_is_admin', 'users', ['is_admin'])
    op.create_index('idx_users_created_at', 'users', ['created_at'])
    op.create_index('idx_users_last_login', 'users', ['last_login'])


def downgrade() -> None:
    """Drop users table."""
    op.drop_index('idx_users_last_login', table_name='users')
    op.drop_index('idx_users_created_at', table_name='users')
    op.drop_index('idx_users_is_admin', table_name='users')
    op.drop_index('idx_users_is_active', table_name='users')
    op.drop_index('idx_users_email', table_name='users')
    op.drop_index('idx_users_username', table_name='users')
    op.drop_table('users') 