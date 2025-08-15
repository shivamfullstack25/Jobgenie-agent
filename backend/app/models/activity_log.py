"""
User Activity Log Models for JobGenie Backend.

This module defines models for tracking user activities throughout
the job search journey, including resume uploads, job searches,
applications, scheduler runs, and other important events.
"""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlmodel import SQLModel, Field, Relationship, JSON, Column, String, DateTime
from sqlalchemy import Index
from pydantic import BaseModel


class ActivityType(str, Enum):
    """Types of user activities that can be logged."""
    
    # Authentication activities
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    PASSWORD_CHANGE = "password_change"
    
    # Resume activities  
    RESUME_UPLOAD = "resume_upload"
    RESUME_UPDATE = "resume_update"
    RESUME_DELETE = "resume_delete"
    RESUME_DOWNLOAD = "resume_download"
    RESUME_ANALYSIS = "resume_analysis"
    RESUME_INSIGHTS = "resume_insights"
    
    # Job search activities
    JOB_SEARCH = "job_search"
    JOB_MATCH = "job_match"
    JOB_APPLY = "job_apply"
    JOB_SAVE = "job_save"
    JOB_VIEW = "job_view"
    
    # Auto-apply activities
    AUTO_APPLY_START = "auto_apply_start"
    AUTO_APPLY_COMPLETE = "auto_apply_complete"
    AUTO_APPLY_STOP = "auto_apply_stop"
    APPLICATION_SUCCESS = "application_success"
    APPLICATION_FAILED = "application_failed"
    
    # Scheduler activities
    SCHEDULER_START = "scheduler_start"
    SCHEDULER_PAUSE = "scheduler_pause"
    SCHEDULER_RESUME = "scheduler_resume"
    SCHEDULER_STOP = "scheduler_stop"
    SCHEDULER_RUN = "scheduler_run"
    
    # Export activities
    EXPORT_REQUEST = "export_request"
    EXPORT_COMPLETE = "export_complete"
    EXPORT_DOWNLOAD = "export_download"
    EXPORT_CSV = "export_csv"
    EXPORT_PDF = "export_pdf"
    
    # Profile activities
    PROFILE_UPDATE = "profile_update"
    AVATAR_UPLOAD = "avatar_upload"
    AVATAR_DELETE = "avatar_delete"
    SETTINGS_UPDATE = "settings_update"
    
    # Chat activities
    CHAT_MESSAGE = "chat_message"
    CHAT_CONVERSATION_START = "chat_conversation_start"
    CHAT_CONVERSATION_END = "chat_conversation_end"
    
    # Cover letter activities
    COVER_LETTER_GENERATE = "cover_letter_generate"
    COVER_LETTER_DOWNLOAD = "cover_letter_download"
    
    # System activities
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ActivityPriority(str, Enum):
    """Priority levels for activities."""
    
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class UserActivityLog(SQLModel, table=True):
    """
    User activity log model for tracking user actions and events.
    
    This model stores a comprehensive log of user activities including:
    - Resume management (upload, update, delete)
    - Job searches and applications
    - Scheduler operations
    - Export activities
    - Authentication events
    - Profile changes
    """
    
    __tablename__ = "user_activity_logs"
    
    # Primary fields
    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
        description="Unique identifier for the activity log entry"
    )
    
    user_id: str = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
        description="ID of the user who performed the activity"
    )
    
    # Activity details
    activity_type: ActivityType = Field(
        nullable=False,
        index=True,
        description="Type of activity performed"
    )
    
    title: str = Field(
        max_length=200,
        nullable=False,
        description="Short title/summary of the activity"
    )
    
    description: str = Field(
        max_length=1000,
        nullable=False,
        description="Detailed description of the activity"
    )
    
    # Priority and categorization
    priority: ActivityPriority = Field(
        default=ActivityPriority.MEDIUM,
        nullable=False,
        index=True,
        description="Priority level of the activity"
    )
    
    category: Optional[str] = Field(
        default=None,
        max_length=100,
        index=True,
        description="Optional category for grouping activities"
    )
    
    tags: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Tags for categorizing and searching activities"
    )
    
    # Metadata and context
    activity_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Additional metadata about the activity"
    )
    
    # References to related entities
    resource_type: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Type of resource involved (e.g., 'resume', 'job', 'application')"
    )
    
    resource_id: Optional[str] = Field(
        default=None,
        index=True,
        description="ID of the resource involved in the activity"
    )
    
    # Technical details
    ip_address: Optional[str] = Field(
        default=None,
        max_length=45,
        description="IP address from which the activity was performed"
    )
    
    user_agent: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User agent string from the request"
    )
    
    session_id: Optional[str] = Field(
        default=None,
        index=True,
        description="Session ID associated with the activity"
    )
    
    # Status and outcome
    status: str = Field(
        default="completed",
        max_length=50,
        index=True,
        description="Status of the activity (completed, failed, pending, etc.)"
    )
    
    success: bool = Field(
        default=True,
        index=True,
        description="Whether the activity was successful"
    )
    
    error_message: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Error message if the activity failed"
    )
    
    # Timing information
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
        description="When the activity occurred"
    )
    
    duration_ms: Optional[int] = Field(
        default=None,
        description="Duration of the activity in milliseconds"
    )
    
    # Audit trail
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), nullable=False),
        description="When this log entry was created"
    )
    
    # Relationships
    user: Optional["User"] = Relationship(back_populates="activity_logs")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the activity log to a dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "activity_type": self.activity_type.value,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "category": self.category,
            "tags": self.tags,
            "metadata": self.metadata,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "status": self.status,
            "success": self.success,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self) -> str:
        return f"<UserActivityLog(id={self.id}, type={self.activity_type}, user={self.user_id})>"


# Request/Response models
class ActivityLogRequest(BaseModel):
    """Request model for creating activity logs."""
    
    activity_type: ActivityType
    title: str = Field(max_length=200)
    description: str = Field(max_length=1000)
    priority: ActivityPriority = ActivityPriority.MEDIUM
    category: Optional[str] = Field(None, max_length=100)
    tags: List[str] = Field(default_factory=list)
    activity_metadata: Dict[str, Any] = Field(default_factory=dict)
    resource_type: Optional[str] = Field(None, max_length=100)
    resource_id: Optional[str] = None


class ActivityLogResponse(BaseModel):
    """Response model for activity logs."""
    
    id: str
    user_id: str
    activity_type: str
    title: str
    description: str
    priority: str
    category: Optional[str]
    tags: List[str]
    metadata: Dict[str, Any]
    resource_type: Optional[str]
    resource_id: Optional[str]
    status: str
    success: bool
    error_message: Optional[str]
    timestamp: str
    duration_ms: Optional[int]
    created_at: str


class ActivityLogListResponse(BaseModel):
    """Response model for activity log lists."""
    
    logs: List[ActivityLogResponse]
    total_count: int
    page_size: int
    page: int
    has_more: bool
    filters_applied: Dict[str, Any]


class ActivityLogStatsResponse(BaseModel):
    """Response model for activity log statistics."""
    
    total_activities: int
    activities_by_type: Dict[str, int]
    activities_by_priority: Dict[str, int]
    recent_activity_count: int
    success_rate: float
    most_active_day: Optional[str]
    most_active_hour: Optional[int]


# Database indexes for performance
__table_args__ = (
    Index("ix_user_activity_logs_user_timestamp", "user_id", "timestamp"),
    Index("ix_user_activity_logs_type_timestamp", "activity_type", "timestamp"),
    Index("ix_user_activity_logs_priority_timestamp", "priority", "timestamp"),
    Index("ix_user_activity_logs_success_timestamp", "success", "timestamp"),
    Index("ix_user_activity_logs_resource", "resource_type", "resource_id"),
    Index("ix_user_activity_logs_category_timestamp", "category", "timestamp"),
) 