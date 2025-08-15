"""Add user_resumes table for multi-resume support

Revision ID: 0002_add_user_resumes
Revises: 0001_initial
Create Date: 2024-01-15 10:30:00.000000

"""
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers, used by Alembic.
revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create user_resumes table and related indexes."""
    
    # Create user_resumes table
    op.create_table('user_resumes',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('stored_filename', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('checksum_sha256', sa.String(length=64), nullable=False),
        sa.Column('tags', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('last_used_at', sa.DateTime(), nullable=True),
        sa.Column('application_count', sa.Integer(), nullable=False),
        sa.Column('download_count', sa.Integer(), nullable=False),
        sa.Column('parsed_text', sa.Text(), nullable=True),
        sa.Column('skills_extracted', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('analysis_metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('analysis_completed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_user_resumes_user_id'),
    )
    
    # Create indexes for performance
    op.create_index('idx_user_resumes_user_id', 'user_resumes', ['user_id'])
    op.create_index('idx_user_resumes_checksum', 'user_resumes', ['checksum_sha256'])
    op.create_index('idx_user_resumes_is_default', 'user_resumes', ['is_default'])
    op.create_index('idx_user_resumes_is_active', 'user_resumes', ['is_active'])
    op.create_index('idx_user_resumes_uploaded_date', 'user_resumes', ['uploaded_at'])
    op.create_index('idx_user_resumes_last_used', 'user_resumes', ['last_used_at'])
    
    # Combined indexes for common queries
    op.create_index('idx_user_resumes_user_active', 'user_resumes', ['user_id', 'is_active'])
    op.create_index('idx_user_resumes_user_default', 'user_resumes', ['user_id', 'is_default'])
    
    # Create GIN index for tags (JSON array search)
    op.create_index('idx_user_resumes_tags_gin', 'user_resumes', ['tags'], postgresql_using='gin')
    
    # Create unique constraint for default resume per user
    # This ensures only one resume can be default per user
    op.create_index(
        'idx_user_default_resume_unique', 
        'user_resumes', 
        ['user_id'], 
        unique=True,
        postgresql_where=sa.text('is_default = true')
    )
    
    # Create unique constraint for filename per user
    op.create_unique_constraint(
        'uq_user_resume_filename', 
        'user_resumes', 
        ['user_id', 'filename']
    )
    
    # Set default values for existing columns
    op.execute("ALTER TABLE user_resumes ALTER COLUMN application_count SET DEFAULT 0")
    op.execute("ALTER TABLE user_resumes ALTER COLUMN download_count SET DEFAULT 0")
    op.execute("ALTER TABLE user_resumes ALTER COLUMN is_default SET DEFAULT false")
    op.execute("ALTER TABLE user_resumes ALTER COLUMN is_active SET DEFAULT true")


def downgrade() -> None:
    """Drop user_resumes table and related indexes."""
    
    # Drop indexes first
    op.drop_index('idx_user_resumes_tags_gin', table_name='user_resumes')
    op.drop_index('idx_user_default_resume_unique', table_name='user_resumes')
    op.drop_index('idx_user_resumes_user_default', table_name='user_resumes')
    op.drop_index('idx_user_resumes_user_active', table_name='user_resumes')
    op.drop_index('idx_user_resumes_last_used', table_name='user_resumes')
    op.drop_index('idx_user_resumes_uploaded_date', table_name='user_resumes')
    op.drop_index('idx_user_resumes_is_active', table_name='user_resumes')
    op.drop_index('idx_user_resumes_is_default', table_name='user_resumes')
    op.drop_index('idx_user_resumes_checksum', table_name='user_resumes')
    op.drop_index('idx_user_resumes_user_id', table_name='user_resumes')
    
    # Drop unique constraints
    op.drop_constraint('uq_user_resume_filename', 'user_resumes', type_='unique')
    
    # Drop foreign key constraint
    op.drop_constraint('fk_user_resumes_user_id', 'user_resumes', type_='foreignkey')
    
    # Drop table
    op.drop_table('user_resumes') 