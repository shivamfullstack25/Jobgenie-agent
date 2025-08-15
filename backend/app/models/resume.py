from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel
from pydantic import BaseModel


class Resume(SQLModel, table=True):
    """Resume file storage model.
    
    Stores basic file metadata and location. The actual file content
    is stored separately in the filesystem (or cloud storage).
    """
    __tablename__ = "resumes"
    
    id: int | None = Field(default=None, primary_key=True)
    original_filename: str
    stored_path: str
    content_type: str
    size_bytes: int
    checksum_sha256: str = Field(index=True)
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    deleted: bool = Field(default=False, index=True)

    # resume_metadata: ResumeMetadata | None = Relationship(back_populates="resume")


class ResumeMetadata(SQLModel, table=True):
    """Resume parsed metadata model.
    
    Stores extracted and parsed information from resume files.
    This is a denormalized structure for early development.
    
    Future normalization considerations:
    - Skills could be moved to a separate skills table with many-to-many relationship
    - Education could be normalized into education_institutions table
    - Work experience could be moved to work_experience table
    - Contact info could be moved to contact_details table
    - Full text could be moved to resume_content table for large text storage
    """
    __tablename__ = "resume_metadata"
    
    id: int | None = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resumes.id", index=True, unique=True)
    full_text: str  # raw extracted text (placeholder; may move to separate table later)
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    years_experience: float | None = None
    education: str | None = None
    skills: str | None = None  # comma-separated for early stage; later normalized table
    parsed_at: datetime = Field(default_factory=datetime.utcnow)

    # resume: Resume | None = Relationship(back_populates="resume_metadata")


# API Models for Resume
class ResumeCreate(BaseModel):
    """Model for creating a new resume."""
    original_filename: str
    content_type: str
    
class ResumeResponse(BaseModel):
    """Model for resume API responses."""
    id: int
    original_filename: str
    stored_path: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime
    deleted: bool
    
    class Config:
        from_attributes = True 