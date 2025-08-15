"""
User Resume Model for JobGenie Backend.

This module defines the UserResume model for multi-resume support,
allowing users to upload, manage, and organize multiple resumes
with tags, default selection, and comprehensive metadata tracking.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4

from sqlmodel import SQLModel, Field, Relationship, JSON, Column, String, Boolean, DateTime, UniqueConstraint, Index
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from pydantic import validator

from app.models.user import User


class UserResume(SQLModel, table=True):
    """
    User Resume model for multi-resume functionality.
    
    Allows users to upload and manage multiple resumes with different
    purposes, tags, and metadata. Supports default resume selection
    and comprehensive tracking for job applications.
    """
    
    __tablename__ = "user_resumes"
    
    # Primary Fields
    id: Optional[str] = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        description="Unique resume identifier"
    )
    
    user_id: str = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
        description="Reference to the user who owns this resume"
    )
    
    # File Information
    filename: str = Field(
        nullable=False,
        max_length=255,
        description="Original filename of the uploaded resume"
    )
    
    stored_filename: str = Field(
        nullable=False,
        max_length=255,
        description="Secure filename for storage (UUID-based)"
    )
    
    file_path: str = Field(
        nullable=False,
        max_length=500,
        description="Full path to the stored resume file"
    )
    
    file_size: int = Field(
        nullable=False,
        description="File size in bytes"
    )
    
    content_type: str = Field(
        nullable=False,
        max_length=100,
        description="MIME type of the uploaded file"
    )
    
    checksum_sha256: str = Field(
        nullable=False,
        max_length=64,
        index=True,
        description="SHA256 checksum for file integrity verification"
    )
    
    # Resume Metadata
    tags: Optional[List[str]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="User-defined tags for resume categorization (e.g., 'Software Engineering', 'Data Science')"
    )
    
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User-provided description or purpose of this resume"
    )
    
    # Status and Configuration
    is_default: bool = Field(
        default=False,
        index=True,
        description="Whether this is the user's default resume for applications"
    )
    
    is_active: bool = Field(
        default=True,
        index=True,
        description="Whether this resume is active and available for use"
    )
    
    # Timestamps
    uploaded_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        index=True,
        description="When the resume was uploaded"
    )
    
    updated_at: Optional[datetime] = Field(
        default=None,
        description="When the resume metadata was last updated"
    )
    
    last_used_at: Optional[datetime] = Field(
        default=None,
        index=True,
        description="When this resume was last used for a job application"
    )
    
    # Usage Statistics
    application_count: int = Field(
        default=0,
        description="Number of times this resume has been used for applications"
    )
    
    download_count: int = Field(
        default=0,
        description="Number of times this resume has been downloaded"
    )
    
    # Analysis Results (Optional)
    parsed_text: Optional[str] = Field(
        default=None,
        description="Extracted text content from the resume"
    )
    
    skills_extracted: Optional[List[str]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="AI-extracted skills from the resume"
    )
    
    analysis_metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Additional metadata from AI analysis"
    )
    
    analysis_completed_at: Optional[datetime] = Field(
        default=None,
        description="When AI analysis was completed"
    )
    
    # Table Constraints
    __table_args__ = (
        # Ensure only one default resume per user
        Index('idx_user_default_resume', 'user_id', 'is_default', unique=True, postgresql_where=Column('is_default') == True),
        
        # Ensure filename uniqueness per user
        UniqueConstraint('user_id', 'filename', name='uq_user_resume_filename'),
        
        # Performance indexes
        Index('idx_user_resumes_user_active', 'user_id', 'is_active'),
        Index('idx_user_resumes_uploaded_date', 'uploaded_at'),
        Index('idx_user_resumes_tags', 'tags', postgresql_using='gin'),
    )
    
    # Relationships
    user: Optional[User] = Relationship(back_populates="resumes")
    
    # Validators
    @validator('tags')
    def validate_tags(cls, v):
        """Validate tags format and content."""
        if v is None:
            return v
        
        if not isinstance(v, list):
            raise ValueError("Tags must be a list")
        
        if len(v) > 20:
            raise ValueError("Maximum 20 tags allowed")
        
        for tag in v:
            if not isinstance(tag, str):
                raise ValueError("All tags must be strings")
            if len(tag.strip()) == 0:
                raise ValueError("Tags cannot be empty")
            if len(tag) > 50:
                raise ValueError("Tag length cannot exceed 50 characters")
        
        # Remove duplicates and normalize
        return list(set(tag.strip().title() for tag in v if tag.strip()))
    
    @validator('filename')
    def validate_filename(cls, v):
        """Validate filename format."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Filename cannot be empty")
        
        # Check for valid file extensions
        valid_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf']
        if not any(v.lower().endswith(ext) for ext in valid_extensions):
            raise ValueError(f"File must have one of these extensions: {', '.join(valid_extensions)}")
        
        return v.strip()
    
    @validator('content_type')
    def validate_content_type(cls, v):
        """Validate content type."""
        valid_types = [
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain',
            'application/rtf'
        ]
        
        if v not in valid_types:
            raise ValueError(f"Content type must be one of: {', '.join(valid_types)}")
        
        return v
    
    def update_usage_stats(self, used_for_application: bool = False, downloaded: bool = False):
        """Update usage statistics."""
        if used_for_application:
            self.application_count += 1
            self.last_used_at = datetime.utcnow()
        
        if downloaded:
            self.download_count += 1
        
        self.updated_at = datetime.utcnow()
    
    def set_as_default(self):
        """Mark this resume as the default."""
        self.is_default = True
        self.updated_at = datetime.utcnow()
    
    def unset_as_default(self):
        """Remove default status from this resume."""
        self.is_default = False
        self.updated_at = datetime.utcnow()
    
    def mark_analysis_complete(self, skills: List[str] = None, metadata: Dict[str, Any] = None):
        """Mark AI analysis as complete with results."""
        self.skills_extracted = skills or []
        self.analysis_metadata = metadata or {}
        self.analysis_completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    @property
    def file_extension(self) -> str:
        """Get file extension from filename."""
        return self.filename.lower().split('.')[-1] if '.' in self.filename else ''
    
    @property
    def is_analyzed(self) -> bool:
        """Check if AI analysis has been completed."""
        return self.analysis_completed_at is not None
    
    @property
    def size_mb(self) -> float:
        """Get file size in megabytes."""
        return round(self.file_size / (1024 * 1024), 2)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "filename": self.filename,
            "file_size_mb": self.size_mb,
            "content_type": self.content_type,
            "tags": self.tags or [],
            "description": self.description,
            "is_default": self.is_default,
            "is_active": self.is_active,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "application_count": self.application_count,
            "download_count": self.download_count,
            "skills_extracted": self.skills_extracted or [],
            "is_analyzed": self.is_analyzed,
            "file_extension": self.file_extension
        }
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
        
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "filename": "john_doe_software_engineer.pdf",
                "tags": ["Software Engineering", "Python", "Backend"],
                "description": "Resume for software engineering positions",
                "is_default": True,
                "is_active": True,
                "file_size_mb": 1.2,
                "application_count": 5,
                "skills_extracted": ["Python", "FastAPI", "PostgreSQL", "Docker"]
            }
        }


class UserResumeCreate(SQLModel):
    """Schema for creating a new user resume."""
    
    tags: Optional[List[str]] = Field(
        default=None,
        description="Optional tags for categorizing the resume"
    )
    
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional description of the resume's purpose"
    )


class UserResumeUpdate(SQLModel):
    """Schema for updating user resume metadata."""
    
    tags: Optional[List[str]] = Field(
        default=None,
        description="Updated tags for the resume"
    )
    
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Updated description"
    )
    
    is_active: Optional[bool] = Field(
        default=None,
        description="Whether the resume should be active"
    )


class UserResumeResponse(SQLModel):
    """Schema for user resume API responses."""
    
    id: str
    filename: str
    file_size_mb: float
    content_type: str
    tags: List[str]
    description: Optional[str]
    is_default: bool
    is_active: bool
    uploaded_at: datetime
    updated_at: Optional[datetime]
    last_used_at: Optional[datetime]
    application_count: int
    download_count: int
    skills_extracted: List[str]
    is_analyzed: bool
    file_extension: str


class UserResumeListResponse(SQLModel):
    """Schema for user resume list API responses."""
    
    resumes: List[UserResumeResponse]
    total_count: int
    default_resume_id: Optional[str]


# Update User model to include resume relationship
User.model_rebuild()

# Export schemas
__all__ = [
    "UserResume",
    "UserResumeCreate", 
    "UserResumeUpdate",
    "UserResumeResponse",
    "UserResumeListResponse"
] 