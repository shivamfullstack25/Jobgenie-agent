from datetime import datetime

from pydantic import BaseModel


class ResumeMetadataOut(BaseModel):
    id: int
    resume_id: int
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    years_experience: float | None = None
    education: str | None = None
    skills: list[str] | None = None
    parsed_at: datetime


class ResumeOut(BaseModel):
    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    checksum_sha256: str
    uploaded_at: datetime
    deleted: bool
    metadata: ResumeMetadataOut | None = None


class ResumeUploadResponse(BaseModel):
    """Response model for resume upload operations."""
    id: int
    original_filename: str
    message: str
    success: bool = True
    
    class Config:
        from_attributes = True


class ResumeInsightsResponse(BaseModel):
    """Response model for resume insights."""
    score: int
    strengths: list[str]
    improvements: list[str]
    keyword_matches: list[str]
    ats_score: int
    recommendations: list[str]


class CoverLetterRequest(BaseModel):
    """Request model for cover letter generation."""
    job_description: str
    company_name: str
    position_title: str
    resume_id: int | None = None


class CoverLetterResponse(BaseModel):
    """Response model for cover letter generation."""
    cover_letter: str
    success: bool = True
    message: str | None = None


class JobMatchingRequest(BaseModel):
    """Request model for job matching."""
    job_description: str
    position_title: str
    company_name: str | None = None
    resume_id: int | None = None


class JobMatchingResponse(BaseModel):
    """Response model for job matching."""
    compatibility_score: float
    matching_skills: list[str]
    missing_skills: list[str]
    recommendations: list[str]
    success: bool = True
    message: str | None = None 