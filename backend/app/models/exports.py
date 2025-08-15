"""
Export Data Models for JobGenie Backend.

This module defines models for exporting user data including job matches,
application logs, resumes, and analytics data in various formats (PDF, CSV, Excel).
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from uuid import uuid4

from sqlmodel import SQLModel, Field, JSON, Column
from pydantic import BaseModel, validator


class ExportFormat(str, Enum):
    """Supported export formats."""
    PDF = "pdf"
    CSV = "csv"
    EXCEL = "xlsx"
    JSON = "json"


class ExportType(str, Enum):
    """Types of data that can be exported."""
    JOB_MATCHES = "job_matches"
    APPLICATION_LOGS = "application_logs"
    RESUMES_DATA = "resumes_data"
    COVER_LETTERS = "cover_letters"
    ANALYTICS_REPORT = "analytics_report"
    USER_PROFILE = "user_profile"
    SCHEDULER_LOGS = "scheduler_logs"


class ExportStatus(str, Enum):
    """Export generation status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


# Database Models
class ExportRequest(SQLModel, table=True):
    """User export request tracking."""
    
    __tablename__ = "export_requests"
    
    id: Optional[str] = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        description="Unique export request identifier"
    )
    
    user_id: str = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
        description="User who requested the export"
    )
    
    export_type: ExportType = Field(
        nullable=False,
        index=True,
        description="Type of data being exported"
    )
    
    export_format: ExportFormat = Field(
        nullable=False,
        description="Format of the export file"
    )
    
    status: ExportStatus = Field(
        default=ExportStatus.PENDING,
        nullable=False,
        index=True,
        description="Current status of the export"
    )
    
    # Request Parameters
    filters: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Filters applied to the export (date range, tags, etc.)"
    )
    
    options: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Export-specific options (template, styling, etc.)"
    )
    
    # File Information
    filename: Optional[str] = Field(
        default=None,
        description="Generated filename for the export"
    )
    
    file_path: Optional[str] = Field(
        default=None,
        description="Server path to the generated file"
    )
    
    file_size: Optional[int] = Field(
        default=None,
        description="Size of the generated file in bytes"
    )
    
    download_url: Optional[str] = Field(
        default=None,
        description="Temporary download URL for the file"
    )
    
    # Timestamps
    requested_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        index=True,
        description="When the export was requested"
    )
    
    started_at: Optional[datetime] = Field(
        default=None,
        description="When export processing started"
    )
    
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When export processing completed"
    )
    
    expires_at: Optional[datetime] = Field(
        default=None,
        index=True,
        description="When the export file expires and should be deleted"
    )
    
    downloaded_at: Optional[datetime] = Field(
        default=None,
        description="When the file was last downloaded"
    )
    
    # Error Information
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if export failed"
    )
    
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Detailed error information for debugging"
    )
    
    # Statistics
    record_count: Optional[int] = Field(
        default=None,
        description="Number of records included in the export"
    )
    
    processing_time_seconds: Optional[float] = Field(
        default=None,
        description="Time taken to generate the export"
    )


# API Request/Response Models
class ExportRequestCreate(BaseModel):
    """Request to create a new export."""
    
    export_type: ExportType
    export_format: ExportFormat
    filters: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "export_type": "job_matches",
                "export_format": "pdf",
                "filters": {
                    "date_from": "2024-01-01",
                    "date_to": "2024-12-31",
                    "platforms": ["linkedin", "indeed"],
                    "min_match_score": 70
                },
                "options": {
                    "include_descriptions": True,
                    "template": "professional",
                    "page_orientation": "portrait"
                }
            }
        }


class ExportRequestResponse(BaseModel):
    """Response after creating an export request."""
    
    id: str
    export_type: ExportType
    export_format: ExportFormat
    status: ExportStatus
    requested_at: datetime
    estimated_completion_time: Optional[int] = None  # seconds
    download_url: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "export_type": "job_matches",
                "export_format": "pdf",
                "status": "pending",
                "requested_at": "2024-01-15T10:30:00Z",
                "estimated_completion_time": 30
            }
        }


class ExportStatusResponse(BaseModel):
    """Response for export status check."""
    
    id: str
    export_type: ExportType
    export_format: ExportFormat
    status: ExportStatus
    requested_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    
    # File information
    filename: Optional[str] = None
    file_size: Optional[int] = None
    download_url: Optional[str] = None
    
    # Progress information
    record_count: Optional[int] = None
    processing_time_seconds: Optional[float] = None
    error_message: Optional[str] = None
    
    # Metadata
    filters: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None


class ExportListResponse(BaseModel):
    """Response for listing user exports."""
    
    exports: List[ExportStatusResponse]
    total_count: int
    active_exports: int
    completed_exports: int
    failed_exports: int


# Data Transfer Objects for Export Content
class JobMatchExportData(BaseModel):
    """Job match data for export."""
    
    job_title: str
    company: str
    location: str
    platform: str
    match_score: Optional[float] = None
    job_url: str
    description: Optional[str] = None
    requirements: Optional[List[str]] = None
    salary_range: Optional[str] = None
    job_type: Optional[str] = None
    remote: Optional[bool] = None
    posted_date: Optional[str] = None
    applied: bool = False
    application_date: Optional[datetime] = None
    application_status: Optional[str] = None
    scraped_at: datetime


class ApplicationLogExportData(BaseModel):
    """Application log data for export."""
    
    job_title: str
    company: str
    platform: str
    job_url: str
    status: str
    applied_at: datetime
    application_id: Optional[str] = None
    cover_letter_used: bool = False
    resume_used: Optional[str] = None
    error_message: Optional[str] = None
    response_time_seconds: Optional[float] = None
    session_id: Optional[str] = None


class ResumeExportData(BaseModel):
    """Resume data for export."""
    
    filename: str
    tags: List[str]
    description: Optional[str] = None
    is_default: bool
    is_active: bool
    uploaded_at: datetime
    last_used_at: Optional[datetime] = None
    application_count: int
    download_count: int
    file_size_mb: float
    skills_extracted: List[str]
    is_analyzed: bool


class CoverLetterExportData(BaseModel):
    """Cover letter data for export."""
    
    job_title: str
    company: str
    generated_at: datetime
    content: str
    template_used: Optional[str] = None
    customizations: Optional[Dict[str, Any]] = None
    used_for_application: bool = False
    application_date: Optional[datetime] = None


class AnalyticsExportData(BaseModel):
    """Analytics data for export."""
    
    metric_name: str
    metric_value: Any
    metric_type: str  # "count", "percentage", "duration", etc.
    period: str  # "daily", "weekly", "monthly", "all_time"
    calculated_at: datetime
    additional_data: Optional[Dict[str, Any]] = None


# Export Filter Models
class DateRangeFilter(BaseModel):
    """Date range filter for exports."""
    
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    
    @validator('date_to')
    def date_to_must_be_after_date_from(cls, v, values):
        if v and values.get('date_from') and v < values['date_from']:
            raise ValueError('date_to must be after date_from')
        return v


class JobMatchesFilter(BaseModel):
    """Filters for job matches export."""
    
    date_range: Optional[DateRangeFilter] = None
    platforms: Optional[List[str]] = None
    min_match_score: Optional[float] = Field(None, ge=0, le=100)
    max_match_score: Optional[float] = Field(None, ge=0, le=100)
    job_types: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    companies: Optional[List[str]] = None
    applied_only: Optional[bool] = None
    remote_only: Optional[bool] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None


class ApplicationLogsFilter(BaseModel):
    """Filters for application logs export."""
    
    date_range: Optional[DateRangeFilter] = None
    platforms: Optional[List[str]] = None
    statuses: Optional[List[str]] = None
    companies: Optional[List[str]] = None
    session_ids: Optional[List[str]] = None
    successful_only: Optional[bool] = None
    failed_only: Optional[bool] = None
    resume_used: Optional[str] = None


# Export Options Models
class PDFExportOptions(BaseModel):
    """Options for PDF exports."""
    
    template: str = "professional"  # professional, minimal, detailed
    page_orientation: str = "portrait"  # portrait, landscape
    include_cover_page: bool = True
    include_summary: bool = True
    include_charts: bool = True
    color_scheme: str = "blue"  # blue, green, purple, grayscale
    font_size: str = "normal"  # small, normal, large
    logo_url: Optional[str] = None
    company_info: Optional[Dict[str, str]] = None


class CSVExportOptions(BaseModel):
    """Options for CSV exports."""
    
    delimiter: str = ","
    include_headers: bool = True
    date_format: str = "YYYY-MM-DD"
    encoding: str = "utf-8"
    quote_style: str = "minimal"  # minimal, all, non_numeric


class ExcelExportOptions(BaseModel):
    """Options for Excel exports."""
    
    include_charts: bool = True
    include_pivot_tables: bool = False
    sheet_names: Optional[Dict[str, str]] = None
    styling: str = "professional"  # professional, minimal, colorful
    freeze_headers: bool = True
    auto_filter: bool = True


# Export helper functions
def get_export_filename(export_type: ExportType, export_format: ExportFormat, user_id: str) -> str:
    """Generate a filename for the export."""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"jobgenie_{export_type.value}_{user_id}_{timestamp}.{export_format.value}"


def get_export_expiry_time() -> datetime:
    """Get the expiry time for export files (7 days from now)."""
    from datetime import timedelta
    return datetime.utcnow() + timedelta(days=7)


# Export all models and types
__all__ = [
    "ExportFormat",
    "ExportType", 
    "ExportStatus",
    "ExportRequest",
    "ExportRequestCreate",
    "ExportRequestResponse",
    "ExportStatusResponse",
    "ExportListResponse",
    "JobMatchExportData",
    "ApplicationLogExportData",
    "ResumeExportData",
    "CoverLetterExportData",
    "AnalyticsExportData",
    "DateRangeFilter",
    "JobMatchesFilter",
    "ApplicationLogsFilter",
    "PDFExportOptions",
    "CSVExportOptions",
    "ExcelExportOptions",
    "get_export_filename",
    "get_export_expiry_time"
] 