"""
Activity Logger Service for JobGenie Backend.

This service provides centralized activity logging functionality
to track user actions throughout the application lifecycle.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import uuid4

from sqlmodel import Session
from fastapi import Request

from app.core.database import get_session
from app.models.activity_log import (
    UserActivityLog,
    ActivityType,
    ActivityPriority
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class ActivityLogger:
    """
    Service for logging user activities with contextual information.
    
    This service provides methods to log various types of user activities
    with appropriate metadata, context, and tracking information.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_activity(
        self,
        user_id: str,
        activity_type: ActivityType,
        title: str,
        description: str,
        priority: ActivityPriority = ActivityPriority.MEDIUM,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> UserActivityLog:
        """
        Log a user activity with comprehensive context.
        
        Args:
            user_id: ID of the user performing the activity
            activity_type: Type of activity being performed
            title: Short title/summary of the activity
            description: Detailed description of the activity
            priority: Priority level of the activity
            category: Optional category for grouping
            tags: Optional tags for categorization
            metadata: Additional metadata about the activity
            resource_type: Type of resource involved
            resource_id: ID of the resource involved
            success: Whether the activity was successful
            error_message: Error message if activity failed
            duration_ms: Duration of the activity in milliseconds
            ip_address: IP address of the user
            user_agent: User agent string
            session_id: Session ID
            
        Returns:
            Created UserActivityLog instance
        """
        try:
            activity_log = UserActivityLog(
                id=str(uuid4()),
                user_id=user_id,
                activity_type=activity_type,
                title=title,
                description=description,
                priority=priority,
                category=category,
                tags=tags or [],
                metadata=metadata or {},
                resource_type=resource_type,
                resource_id=resource_id,
                success=success,
                error_message=error_message,
                duration_ms=duration_ms,
                ip_address=ip_address,
                user_agent=user_agent,
                session_id=session_id,
                timestamp=datetime.utcnow(),
                created_at=datetime.utcnow()
            )
            
            self.db.add(activity_log)
            self.db.commit()
            self.db.refresh(activity_log)
            
            logger.info(f"Logged activity {activity_type.value} for user {user_id}: {title}")
            
            return activity_log
            
        except Exception as e:
            logger.error(f"Failed to log activity for user {user_id}: {e}")
            self.db.rollback()
            raise
    
    # =============================================================================
    # RESUME ACTIVITIES
    # =============================================================================
    
    def log_resume_upload(
        self,
        user_id: str,
        filename: str,
        file_size: int,
        checksum: str,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log resume upload activity."""
        
        upload_metadata = {
            "filename": filename,
            "file_size_bytes": file_size,
            "checksum": checksum,
            **(metadata or {})
        }
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.UPLOAD,
            title=f"Resume uploaded: {filename}",
            description=f"Uploaded resume file '{filename}' ({file_size} bytes)",
            priority=ActivityPriority.MEDIUM,
            category="Resume Management",
            tags=tags or ["resume", "upload"],
            metadata=upload_metadata,
            resource_type="resume",
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_resume_update(
        self,
        user_id: str,
        resume_id: str,
        changes: Dict[str, Any],
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log resume update activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.RESUME_UPDATE,
            title="Resume updated",
            description=f"Updated resume with changes: {', '.join(changes.keys())}",
            priority=ActivityPriority.MEDIUM,
            category="Resume Management",
            tags=["resume", "update"],
            metadata={"changes": changes},
            resource_type="resume",
            resource_id=resume_id,
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_resume_delete(
        self,
        user_id: str,
        resume_id: str,
        filename: str,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log resume deletion activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.RESUME_DELETE,
            title=f"Resume deleted: {filename}",
            description=f"Deleted resume file '{filename}'",
            priority=ActivityPriority.MEDIUM,
            category="Resume Management",
            tags=["resume", "delete"],
            metadata={"filename": filename},
            resource_type="resume",
            resource_id=resume_id,
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    # =============================================================================
    # JOB SEARCH ACTIVITIES
    # =============================================================================
    
    def log_job_search(
        self,
        user_id: str,
        search_params: Dict[str, Any],
        results_count: int,
        duration_ms: Optional[int] = None,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log job search activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.JOB_SEARCH,
            title=f"Job search completed - {results_count} results",
            description=f"Searched for jobs with parameters: {search_params}",
            priority=ActivityPriority.MEDIUM,
            category="Job Search",
            tags=["job-search", "search"],
            metadata={
                "search_parameters": search_params,
                "results_count": results_count
            },
            duration_ms=duration_ms,
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_job_application(
        self,
        user_id: str,
        job_id: str,
        company: str,
        position: str,
        success: bool = True,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> UserActivityLog:
        """Log job application activity."""
        
        activity_type = ActivityType.APPLICATION_SUCCESS if success else ActivityType.APPLICATION_FAILED
        title = f"Applied to {position} at {company}" if success else f"Failed to apply to {position} at {company}"
        
        application_metadata = {
            "job_id": job_id,
            "company": company,
            "position": position,
            **(metadata or {})
        }
        
        return self.log_activity(
            user_id=user_id,
            activity_type=activity_type,
            title=title,
            description=f"Job application for {position} position at {company}",
            priority=ActivityPriority.HIGH if success else ActivityPriority.CRITICAL,
            category="Applications",
            tags=["application", "job", company.lower().replace(" ", "-")],
            metadata=application_metadata,
            resource_type="job",
            resource_id=job_id,
            success=success,
            error_message=error_message,
            duration_ms=duration_ms
        )
    
    def log_job_save(
        self,
        user_id: str,
        job_id: str,
        company: str,
        position: str,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log job save activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.JOB_SAVE,
            title=f"Saved job: {position} at {company}",
            description=f"Saved job posting for {position} position at {company}",
            priority=ActivityPriority.LOW,
            category="Job Search",
            tags=["job", "save", company.lower().replace(" ", "-")],
            metadata={
                "job_id": job_id,
                "company": company,
                "position": position
            },
            resource_type="job",
            resource_id=job_id,
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    # =============================================================================
    # SCHEDULER ACTIVITIES
    # =============================================================================
    
    def log_scheduler_start(
        self,
        user_id: str,
        next_run_time: Optional[datetime] = None,
        preferences: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log scheduler start activity."""
        
        scheduler_metadata = {
            "next_run_time": next_run_time.isoformat() if next_run_time else None,
            "preferences": preferences or {}
        }
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.SCHEDULER_START,
            title="Scheduler started",
            description="Started automated job search scheduler",
            priority=ActivityPriority.HIGH,
            category="Scheduler",
            tags=["scheduler", "automation", "start"],
            metadata=scheduler_metadata,
            resource_type="scheduler",
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_scheduler_pause(
        self,
        user_id: str,
        paused_by_user: bool = True,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log scheduler pause activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.SCHEDULER_PAUSE,
            title="Scheduler paused",
            description="Paused automated job search scheduler",
            priority=ActivityPriority.MEDIUM,
            category="Scheduler",
            tags=["scheduler", "automation", "pause"],
            metadata={"paused_by_user": paused_by_user},
            resource_type="scheduler",
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_scheduler_resume(
        self,
        user_id: str,
        next_run_time: Optional[datetime] = None,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log scheduler resume activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.SCHEDULER_RESUME,
            title="Scheduler resumed",
            description="Resumed automated job search scheduler",
            priority=ActivityPriority.HIGH,
            category="Scheduler",
            tags=["scheduler", "automation", "resume"],
            metadata={
                "next_run_time": next_run_time.isoformat() if next_run_time else None
            },
            resource_type="scheduler",
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_scheduler_run(
        self,
        user_id: str,
        session_id: str,
        run_type: str,
        applications_attempted: int,
        applications_successful: int,
        duration_ms: Optional[int] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> UserActivityLog:
        """Log scheduler run activity."""
        
        activity_type = ActivityType.SCHEDULER_RUN
        title = f"Scheduler run completed - {applications_successful}/{applications_attempted} applications"
        
        if not success:
            title = f"Scheduler run failed - {error_message}"
        
        run_metadata = {
            "session_id": session_id,
            "run_type": run_type,
            "applications_attempted": applications_attempted,
            "applications_successful": applications_successful,
            "success_rate": (applications_successful / applications_attempted * 100) if applications_attempted > 0 else 0
        }
        
        return self.log_activity(
            user_id=user_id,
            activity_type=activity_type,
            title=title,
            description=f"Automated job search run ({run_type}) completed",
            priority=ActivityPriority.HIGH,
            category="Scheduler",
            tags=["scheduler", "automation", "run", run_type],
            metadata=run_metadata,
            resource_type="scheduler_session",
            resource_id=session_id,
            success=success,
            error_message=error_message,
            duration_ms=duration_ms
        )
    
    # =============================================================================
    # EXPORT ACTIVITIES
    # =============================================================================
    
    def log_export_request(
        self,
        user_id: str,
        export_type: str,
        export_format: str,
        export_id: str,
        filters: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log export request activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.EXPORT,
            title=f"Export requested: {export_type} as {export_format.upper()}",
            description=f"Requested {export_type} export in {export_format.upper()} format",
            priority=ActivityPriority.MEDIUM,
            category="Export",
            tags=["export", export_type, export_format],
            metadata={
                "export_type": export_type,
                "export_format": export_format,
                "filters": filters or {}
            },
            resource_type="export",
            resource_id=export_id,
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    # =============================================================================
    # AUTHENTICATION ACTIVITIES
    # =============================================================================
    
    def log_login(
        self,
        user_id: str,
        login_method: str = "email",
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log user login activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.LOGIN,
            title="User logged in",
            description=f"User logged in using {login_method}",
            priority=ActivityPriority.LOW,
            category="Authentication",
            tags=["auth", "login"],
            metadata={"login_method": login_method},
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    def log_logout(
        self,
        user_id: str,
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log user logout activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.LOGOUT,
            title="User logged out",
            description="User logged out of the system",
            priority=ActivityPriority.LOW,
            category="Authentication",
            tags=["auth", "logout"],
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )
    
    # =============================================================================
    # PROFILE ACTIVITIES
    # =============================================================================
    
    def log_profile_update(
        self,
        user_id: str,
        updated_fields: List[str],
        request: Optional[Request] = None
    ) -> UserActivityLog:
        """Log profile update activity."""
        
        return self.log_activity(
            user_id=user_id,
            activity_type=ActivityType.PROFILE_UPDATE,
            title="Profile updated",
            description=f"Updated profile fields: {', '.join(updated_fields)}",
            priority=ActivityPriority.MEDIUM,
            category="Profile",
            tags=["profile", "update"],
            metadata={"updated_fields": updated_fields},
            ip_address=request.client.host if request else None,
            user_agent=request.headers.get("user-agent") if request else None
        )


# Convenience function for getting activity logger
def get_activity_logger(db: Session = None) -> ActivityLogger:
    """Get an ActivityLogger instance with database session."""
    if db is None:
        db = next(get_session())
    return ActivityLogger(db)


# Convenience function for backward compatibility
def log_activity(
    user_id: str,
    activity_type: ActivityType,
    description: str,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    db: Optional[Session] = None
) -> Optional[UserActivityLog]:
    """
    Convenience function to log activity without instantiating ActivityLogger.
    
    Args:
        user_id: ID of the user performing the activity
        activity_type: Type of activity being logged
        description: Human-readable description of the activity
        resource_type: Type of resource being acted upon
        resource_id: ID of the resource being acted upon
        metadata: Additional metadata about the activity
        db: Database session (optional, will create one if not provided)
    
    Returns:
        The created UserActivityLog instance or None if failed
    """
    try:
        if db is None:
            db = next(get_session())
        
        logger_instance = ActivityLogger(db)
        return logger_instance.log_activity(
            user_id=user_id,
            activity_type=activity_type,
            description=description,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata=metadata or {}
        )
    except Exception as e:
        logger.error(f"Failed to log activity: {e}")
        return None


# Export
__all__ = ["ActivityLogger", "get_activity_logger", "log_activity"] 