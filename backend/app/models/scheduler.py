"""
Scheduler Status Models for JobGenie Backend.

This module defines models for tracking scheduler status, user preferences,
session history, and analytics data for the autonomous job search assistant.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any
from uuid import uuid4

from sqlmodel import SQLModel, Field, JSON, Column, Index
from pydantic import BaseModel, validator


class SchedulerStatus(str, Enum):
    """Scheduler execution status."""
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class SessionStatus(str, Enum):
    """Individual session status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PlatformType(str, Enum):
    """Supported job platforms."""
    LINKEDIN = "linkedin"
    INDEED = "indeed"
    GLASSDOOR = "glassdoor"
    MONSTER = "monster"
    ZIPRECRUITER = "ziprecruiter"
    GENERIC = "generic"


# Database Models
class UserSchedulerStatus(SQLModel, table=True):
    """
    User scheduler status tracking.
    
    Stores the current state of each user's scheduler including
    preferences, execution status, and performance metrics.
    """
    
    __tablename__ = "user_scheduler_status"
    
    id: Optional[str] = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        description="Unique scheduler status identifier"
    )
    
    user_id: str = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
        description="Reference to the user"
    )
    
    # Status Information
    status: SchedulerStatus = Field(
        default=SchedulerStatus.DISABLED,
        nullable=False,
        index=True,
        description="Current scheduler status"
    )
    
    enabled: bool = Field(
        default=False,
        nullable=False,
        index=True,
        description="Whether the scheduler is enabled by the user"
    )
    
    paused_by_user: bool = Field(
        default=False,
        nullable=False,
        description="Whether the scheduler was paused by user action"
    )
    
    # Scheduling Configuration
    preferred_search_hour: int = Field(
        default=6,
        ge=0,
        le=23,
        description="Preferred hour of day to run searches (0-23 UTC)"
    )
    
    search_days: List[int] = Field(
        default=[0, 1, 2, 3, 4],  # Weekdays
        sa_column=Column(JSON),
        description="Days of week to run searches (0=Sunday, 6=Saturday)"
    )
    
    max_daily_applications: int = Field(
        default=25,
        ge=1,
        le=50,
        description="Maximum applications per day"
    )
    
    # User Preferences
    job_keywords: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Job search keywords"
    )
    
    preferred_locations: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Preferred job locations"
    )
    
    preferred_job_types: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Preferred job types (full-time, part-time, contract)"
    )
    
    experience_levels: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Target experience levels"
    )
    
    salary_range: Optional[Dict[str, int]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Preferred salary range (min/max)"
    )
    
    remote_only: bool = Field(
        default=False,
        description="Only apply to remote jobs"
    )
    
    excluded_companies: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Companies to exclude from applications"
    )
    
    enabled_platforms: List[PlatformType] = Field(
        default=[PlatformType.LINKEDIN, PlatformType.INDEED],
        sa_column=Column(JSON),
        description="Enabled job platforms"
    )
    
    # Execution History
    last_run_at: Optional[datetime] = Field(
        default=None,
        index=True,
        description="When the scheduler last ran"
    )
    
    next_run_at: Optional[datetime] = Field(
        default=None,
        index=True,
        description="When the scheduler will next run"
    )
    
    total_runs: int = Field(
        default=0,
        description="Total number of scheduler runs"
    )
    
    successful_runs: int = Field(
        default=0,
        description="Number of successful runs"
    )
    
    failed_runs: int = Field(
        default=0,
        description="Number of failed runs"
    )
    
    # Performance Metrics
    total_jobs_found: int = Field(
        default=0,
        description="Total jobs found across all runs"
    )
    
    total_applications: int = Field(
        default=0,
        description="Total applications submitted"
    )
    
    successful_applications: int = Field(
        default=0,
        description="Number of successful applications"
    )
    
    average_match_score: Optional[float] = Field(
        default=None,
        description="Average job match score"
    )
    
    average_run_duration: Optional[float] = Field(
        default=None,
        description="Average run duration in seconds"
    )
    
    # Error Information
    last_error: Optional[str] = Field(
        default=None,
        description="Last error message"
    )
    
    last_error_at: Optional[datetime] = Field(
        default=None,
        description="When the last error occurred"
    )
    
    error_count: int = Field(
        default=0,
        description="Number of consecutive errors"
    )
    
    # Timestamps
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        description="When the scheduler status was created"
    )
    
    updated_at: Optional[datetime] = Field(
        default=None,
        description="When the scheduler status was last updated"
    )
    
    # Table Constraints and Indexes
    __table_args__ = (
        Index('idx_user_scheduler_status_user_enabled', 'user_id', 'enabled'),
        Index('idx_user_scheduler_status_status', 'status'),
        Index('idx_user_scheduler_status_next_run', 'next_run_at'),
        Index('idx_user_scheduler_status_last_run', 'last_run_at'),
    )
    
    @property
    def success_rate(self) -> float:
        """Calculate scheduler success rate."""
        if self.total_runs == 0:
            return 0.0
        return (self.successful_runs / self.total_runs) * 100
    
    @property
    def application_success_rate(self) -> float:
        """Calculate application success rate."""
        if self.total_applications == 0:
            return 0.0
        return (self.successful_applications / self.total_applications) * 100
    
    def calculate_next_run(self) -> Optional[datetime]:
        """Calculate the next run time based on preferences."""
        if not self.enabled or self.status != SchedulerStatus.ACTIVE:
            return None
        
        now = datetime.utcnow()
        current_day = now.weekday()  # 0=Monday, 6=Sunday
        current_hour = now.hour
        
        # Convert Python weekday (0=Monday) to our format (0=Sunday)
        current_day_our_format = (current_day + 1) % 7
        
        # Check if we should run today
        if (current_day_our_format in self.search_days and 
            current_hour < self.preferred_search_hour):
            # Run today at preferred hour
            next_run = now.replace(
                hour=self.preferred_search_hour,
                minute=0,
                second=0,
                microsecond=0
            )
        else:
            # Find next available day
            for days_ahead in range(1, 8):
                future_date = now + timedelta(days=days_ahead)
                future_day = (future_date.weekday() + 1) % 7
                
                if future_day in self.search_days:
                    next_run = future_date.replace(
                        hour=self.preferred_search_hour,
                        minute=0,
                        second=0,
                        microsecond=0
                    )
                    break
            else:
                # This shouldn't happen if search_days is not empty
                next_run = now + timedelta(days=1)
        
        return next_run
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status.value,
            "enabled": self.enabled,
            "paused_by_user": self.paused_by_user,
            "preferences": {
                "preferred_search_hour": self.preferred_search_hour,
                "search_days": self.search_days,
                "max_daily_applications": self.max_daily_applications,
                "job_keywords": self.job_keywords,
                "preferred_locations": self.preferred_locations,
                "preferred_job_types": self.preferred_job_types,
                "experience_levels": self.experience_levels,
                "salary_range": self.salary_range,
                "remote_only": self.remote_only,
                "excluded_companies": self.excluded_companies,
                "enabled_platforms": [p.value for p in self.enabled_platforms]
            },
            "execution": {
                "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
                "next_run_at": self.next_run_at.isoformat() if self.next_run_at else None,
                "total_runs": self.total_runs,
                "successful_runs": self.successful_runs,
                "failed_runs": self.failed_runs,
                "success_rate": self.success_rate
            },
            "metrics": {
                "total_jobs_found": self.total_jobs_found,
                "total_applications": self.total_applications,
                "successful_applications": self.successful_applications,
                "application_success_rate": self.application_success_rate,
                "average_match_score": self.average_match_score,
                "average_run_duration": self.average_run_duration
            },
            "error_info": {
                "last_error": self.last_error,
                "last_error_at": self.last_error_at.isoformat() if self.last_error_at else None,
                "error_count": self.error_count
            },
            "timestamps": {
                "created_at": self.created_at.isoformat(),
                "updated_at": self.updated_at.isoformat() if self.updated_at else None
            }
        }


class SchedulerSession(SQLModel, table=True):
    """
    Individual scheduler session tracking.
    
    Records each execution of the scheduler with detailed
    information about jobs found, applications made, and results.
    """
    
    __tablename__ = "scheduler_sessions"
    
    id: Optional[str] = Field(
        default_factory=lambda: str(uuid4()),
        primary_key=True,
        description="Unique session identifier"
    )
    
    user_id: str = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
        description="Reference to the user"
    )
    
    # Session Information
    status: SessionStatus = Field(
        default=SessionStatus.PENDING,
        nullable=False,
        index=True,
        description="Current session status"
    )
    
    session_type: str = Field(
        default="scheduled",
        description="Type of session (scheduled, manual, test)"
    )
    
    # Execution Details
    started_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        index=True,
        description="When the session started"
    )
    
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When the session completed"
    )
    
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Session duration in seconds"
    )
    
    # Job Search Results
    total_jobs_found: int = Field(
        default=0,
        description="Total jobs found in this session"
    )
    
    jobs_after_filtering: int = Field(
        default=0,
        description="Jobs remaining after applying filters"
    )
    
    jobs_attempted: int = Field(
        default=0,
        description="Number of jobs attempted for application"
    )
    
    successful_applications: int = Field(
        default=0,
        description="Number of successful applications"
    )
    
    failed_applications: int = Field(
        default=0,
        description="Number of failed applications"
    )
    
    skipped_applications: int = Field(
        default=0,
        description="Number of skipped applications"
    )
    
    # Platform Breakdown
    platform_stats: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Statistics broken down by platform"
    )
    
    # Search Parameters Used
    search_parameters: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Search parameters used for this session"
    )
    
    # Results and Metrics
    average_match_score: Optional[float] = Field(
        default=None,
        description="Average job match score for this session"
    )
    
    top_match_score: Optional[float] = Field(
        default=None,
        description="Highest job match score found"
    )
    
    companies_applied: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Companies applied to in this session"
    )
    
    job_types_applied: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Job types applied for in this session"
    )
    
    # Error Information
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if session failed"
    )
    
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="Detailed error information"
    )
    
    # Celery Task Information
    task_id: Optional[str] = Field(
        default=None,
        index=True,
        description="Celery task ID for tracking"
    )
    
    # Table Constraints and Indexes
    __table_args__ = (
        Index('idx_scheduler_sessions_user_started', 'user_id', 'started_at'),
        Index('idx_scheduler_sessions_status', 'status'),
        Index('idx_scheduler_sessions_task_id', 'task_id'),
    )
    
    @property
    def success_rate(self) -> float:
        """Calculate session application success rate."""
        total_attempted = self.successful_applications + self.failed_applications
        if total_attempted == 0:
            return 0.0
        return (self.successful_applications / total_attempted) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status.value,
            "session_type": self.session_type,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": self.duration_seconds,
            "job_results": {
                "total_found": self.total_jobs_found,
                "after_filtering": self.jobs_after_filtering,
                "attempted": self.jobs_attempted,
                "successful": self.successful_applications,
                "failed": self.failed_applications,
                "skipped": self.skipped_applications,
                "success_rate": self.success_rate
            },
            "metrics": {
                "average_match_score": self.average_match_score,
                "top_match_score": self.top_match_score,
                "companies_applied": self.companies_applied,
                "job_types_applied": self.job_types_applied
            },
            "platform_stats": self.platform_stats,
            "search_parameters": self.search_parameters,
            "error_info": {
                "error_message": self.error_message,
                "error_details": self.error_details
            },
            "task_id": self.task_id
        }


# API Request/Response Models
class SchedulerPreferencesRequest(BaseModel):
    """Request model for updating scheduler preferences."""
    
    preferred_search_hour: int = Field(6, ge=0, le=23)
    search_days: List[int] = Field([0, 1, 2, 3, 4])
    max_daily_applications: int = Field(25, ge=1, le=50)
    job_keywords: List[str] = Field(default_factory=list, max_items=20)
    preferred_locations: List[str] = Field(default_factory=list, max_items=10)
    preferred_job_types: List[str] = Field(default_factory=list, max_items=5)
    experience_levels: List[str] = Field(default_factory=list, max_items=5)
    salary_range: Optional[Dict[str, int]] = None
    remote_only: bool = False
    excluded_companies: List[str] = Field(default_factory=list, max_items=50)
    enabled_platforms: List[PlatformType] = Field(default=[PlatformType.LINKEDIN, PlatformType.INDEED])
    
    @validator('search_days')
    def validate_search_days(cls, v):
        if not v:
            raise ValueError("At least one search day must be specified")
        if not all(0 <= day <= 6 for day in v):
            raise ValueError("Search days must be between 0 (Sunday) and 6 (Saturday)")
        return v
    
    @validator('salary_range')
    def validate_salary_range(cls, v):
        if v and ('min' in v and 'max' in v):
            if v['min'] >= v['max']:
                raise ValueError("Minimum salary must be less than maximum salary")
        return v


class SchedulerStatusResponse(BaseModel):
    """Response model for scheduler status."""
    
    status: SchedulerStatus
    enabled: bool
    paused_by_user: bool
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    total_runs: int = 0
    success_rate: float = 0.0
    total_applications: int = 0
    application_success_rate: float = 0.0
    preferences: Optional[SchedulerPreferencesRequest] = None
    error_info: Optional[Dict[str, Any]] = None


class SchedulerControlResponse(BaseModel):
    """Response model for scheduler control actions."""
    
    message: str
    status: SchedulerStatus
    enabled: bool
    next_run_at: Optional[datetime] = None
    action_timestamp: datetime = Field(default_factory=datetime.utcnow)


class SchedulerSessionListResponse(BaseModel):
    """Response model for listing scheduler sessions."""
    
    sessions: List[Dict[str, Any]]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class SchedulerAnalyticsResponse(BaseModel):
    """Response model for scheduler analytics."""
    
    overview: Dict[str, Any]
    performance_trends: List[Dict[str, Any]]
    platform_breakdown: Dict[str, Any]
    success_metrics: Dict[str, Any]
    recent_sessions: List[Dict[str, Any]]


# Export all models
__all__ = [
    "SchedulerStatus",
    "SessionStatus", 
    "PlatformType",
    "UserSchedulerStatus",
    "SchedulerSession",
    "SchedulerPreferencesRequest",
    "SchedulerStatusResponse",
    "SchedulerControlResponse",
    "SchedulerSessionListResponse",
    "SchedulerAnalyticsResponse"
] 