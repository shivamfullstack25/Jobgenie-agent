"""Add profile fields to users table

Revision ID: 0006
Revises: 0005
Create Date: 2024-12-19 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    """Add profile fields to users table."""
    
    # Add personal information fields
    op.add_column('users', sa.Column('first_name', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('last_name', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('display_name', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('bio', sa.String(length=500), nullable=True))
    
    # Add avatar fields
    op.add_column('users', sa.Column('avatar_url', sa.String(length=500), nullable=True))
    op.add_column('users', sa.Column('avatar_filename', sa.String(length=255), nullable=True))
    
    # Add job preferences fields
    op.add_column('users', sa.Column('job_preferences', sa.JSON(), nullable=True, default={}))
    op.add_column('users', sa.Column('preferred_locations', sa.JSON(), nullable=True, default=[]))
    op.add_column('users', sa.Column('preferred_job_types', sa.JSON(), nullable=True, default=[]))
    op.add_column('users', sa.Column('preferred_industries', sa.JSON(), nullable=True, default=[]))
    op.add_column('users', sa.Column('salary_expectations', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('skills', sa.JSON(), nullable=True, default=[]))
    
    # Add contact and social information
    op.add_column('users', sa.Column('phone_number', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('linkedin_url', sa.String(length=500), nullable=True))
    op.add_column('users', sa.Column('github_url', sa.String(length=500), nullable=True))
    op.add_column('users', sa.Column('portfolio_url', sa.String(length=500), nullable=True))
    
    # Add profile completion fields
    op.add_column('users', sa.Column('profile_completed', sa.Boolean(), nullable=False, default=False))
    op.add_column('users', sa.Column('profile_completion_percentage', sa.Integer(), nullable=False, default=0))
    
    # Add preferences and settings
    op.add_column('users', sa.Column('notification_preferences', sa.JSON(), nullable=True, default={}))
    op.add_column('users', sa.Column('privacy_settings', sa.JSON(), nullable=True, default={}))
    
    # Add professional information
    op.add_column('users', sa.Column('current_position', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('current_company', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('years_of_experience', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('education_level', sa.String(length=50), nullable=True))
    
    # Add profile activity tracking
    op.add_column('users', sa.Column('profile_last_updated', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('avatar_last_updated', sa.DateTime(timezone=True), nullable=True))
    
    # Create indexes for performance
    op.create_index('ix_users_first_name', 'users', ['first_name'])
    op.create_index('ix_users_last_name', 'users', ['last_name'])
    op.create_index('ix_users_display_name', 'users', ['display_name'])
    op.create_index('ix_users_current_position', 'users', ['current_position'])
    op.create_index('ix_users_current_company', 'users', ['current_company'])
    op.create_index('ix_users_years_of_experience', 'users', ['years_of_experience'])
    op.create_index('ix_users_education_level', 'users', ['education_level'])
    op.create_index('ix_users_profile_completed', 'users', ['profile_completed'])
    op.create_index('ix_users_profile_completion_percentage', 'users', ['profile_completion_percentage'])
    op.create_index('ix_users_profile_last_updated', 'users', ['profile_last_updated'])


def downgrade():
    """Remove profile fields from users table."""
    
    # Drop indexes
    op.drop_index('ix_users_profile_last_updated', 'users')
    op.drop_index('ix_users_profile_completion_percentage', 'users')
    op.drop_index('ix_users_profile_completed', 'users')
    op.drop_index('ix_users_education_level', 'users')
    op.drop_index('ix_users_years_of_experience', 'users')
    op.drop_index('ix_users_current_company', 'users')
    op.drop_index('ix_users_current_position', 'users')
    op.drop_index('ix_users_display_name', 'users')
    op.drop_index('ix_users_last_name', 'users')
    op.drop_index('ix_users_first_name', 'users')
    
    # Drop columns
    op.drop_column('users', 'avatar_last_updated')
    op.drop_column('users', 'profile_last_updated')
    op.drop_column('users', 'education_level')
    op.drop_column('users', 'years_of_experience')
    op.drop_column('users', 'current_company')
    op.drop_column('users', 'current_position')
    op.drop_column('users', 'privacy_settings')
    op.drop_column('users', 'notification_preferences')
    op.drop_column('users', 'profile_completion_percentage')
    op.drop_column('users', 'profile_completed')
    op.drop_column('users', 'portfolio_url')
    op.drop_column('users', 'github_url')
    op.drop_column('users', 'linkedin_url')
    op.drop_column('users', 'phone_number')
    op.drop_column('users', 'skills')
    op.drop_column('users', 'salary_expectations')
    op.drop_column('users', 'preferred_industries')
    op.drop_column('users', 'preferred_job_types')
    op.drop_column('users', 'preferred_locations')
    op.drop_column('users', 'job_preferences')
    op.drop_column('users', 'avatar_filename')
    op.drop_column('users', 'avatar_url')
    op.drop_column('users', 'bio')
    op.drop_column('users', 'display_name')
    op.drop_column('users', 'last_name')
    op.drop_column('users', 'first_name') 