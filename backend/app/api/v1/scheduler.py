"""
Scheduler Control API Endpoints for JobGenie Autonomous AI Assistant.

This module provides comprehensive scheduler control functionality including:
- Start/pause/resume scheduler operations
- User scheduler status management with database persistence
- Session monitoring and analytics
- Admin oversight and control
- Real-time status updates and notifications
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, status
from fastapi.security import HTTPBearer
from sqlmodel import Session, select, and_, or_
from pydantic import BaseModel, Field, validator

from app.core.dependencies import get_current_user, get_current_active_user
from app.core.database import get_session
from app.core.security import verify_admin_access
from app.core.celery_worker import (
    celery_app, 
    add_user_to_scheduler, 
    remove_user_from_scheduler,
    update_user_schedule,
    get_active_schedulers
)
from app.tasks.scheduler import run_user_job_search
from app.models.user import User
from app.models.scheduler import (
    UserSchedulerStatus,
    SchedulerSession,
    SchedulerStatus,
    SessionStatus,
    PlatformType,
    SchedulerPreferencesRequest,
    SchedulerStatusResponse,
    SchedulerControlResponse,
    SchedulerSessionListResponse
)
from app.core.logging import get_logger, log_user_action
from app.realtime.notifications import push_notification

logger = get_logger(__name__)
router = APIRouter(prefix="/scheduler", tags=["Scheduler Control"])
security = HTTPBearer()

# Request/Response Models
class SchedulerPreferences(BaseModel):
    """User preferences for the scheduler."""
    auto_scheduler_enabled: bool = False
    preferred_search_hour: int = Field(6, ge=0, le=23, description="Hour of day to run search (0-23 UTC)")
    search_days: List[int] = Field([0, 1, 2, 3, 4], description="Days of week to run (0=Sunday, 6=Saturday)")
    max_daily_applications: int = Field(25, ge=1, le=50, description="Maximum applications per day")
    job_keywords: List[str] = Field(default_factory=list, max_items=20)
    preferred_locations: List[str] = Field(default_factory=list, max_items=10)
    preferred_job_types: List[str] = Field(default_factory=list, max_items=5)
    experience_levels: List[str] = Field(default_factory=list, max_items=5)
    salary_range: Optional[Dict[str, int]] = None
    remote_only: bool = False
    excluded_companies: List[str] = Field(default_factory=list, max_items=50)
    platform_credentials: Dict[str, str] = Field(default_factory=dict)
    
    @validator('search_days')
    def validate_search_days(cls, v):
        """Validate search days are valid weekdays."""
        if not all(0 <= day <= 6 for day in v):
            raise ValueError("Search days must be between 0 (Sunday) and 6 (Saturday)")
        return v
    
    @validator('platform_credentials')
    def validate_credentials(cls, v):
        """Validate platform credentials structure."""
        supported_platforms = ['linkedin', 'indeed', 'glassdoor', 'monster', 'ziprecruiter']
        for platform in v.keys():
            if platform not in supported_platforms:
                raise ValueError(f"Unsupported platform: {platform}")
        return v

class SchedulerStatus(BaseModel):
    """Current scheduler status for a user."""
    enabled: bool
    next_run: Optional[datetime] = None
    last_run: Optional[datetime] = None
    total_jobs_found: int = 0
    total_applications: int = 0
    success_rate: float = 0.0
    preferences: Optional[SchedulerPreferences] = None

class SessionInfo(BaseModel):
    """Information about a scheduler session."""
    session_id: str
    user_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: str
    jobs_found: int = 0
    jobs_applied: int = 0
    jobs_failed: int = 0
    jobs_skipped: int = 0
    success_rate: float = 0.0
    error_message: Optional[str] = None

class SchedulerInsights(BaseModel):
    """User insights from scheduler activity."""
    user_id: str
    period_days: int
    total_applications: int
    successful_applications: int
    success_rate: float
    top_companies: List[tuple]
    top_platforms: List[tuple]
    recommendations: List[str]
    timestamp: datetime

class AdminSchedulerOverview(BaseModel):
    """Admin overview of scheduler system."""
    total_users: int
    active_schedulers: int
    total_scheduled_tasks: int
    system_tasks: int
    scheduler_status: str
    daily_applications: int
    success_rate: float
    top_performing_users: List[Dict[str, Any]]
    recent_errors: List[Dict[str, Any]]

class TaskStatus(BaseModel):
    """Status of a Celery task."""
    task_id: str
    status: str
    result: Optional[Any] = None
    traceback: Optional[str] = None
    date_done: Optional[datetime] = None

# User Scheduler Management Endpoints

@router.post("/enable", response_model=SchedulerStatus)
async def enable_scheduler(
    preferences: SchedulerPreferences,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Enable the auto-scheduler for the current user with specified preferences.
    """
    try:
        # Validate user can use scheduler
        if not current_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account must be active to use scheduler"
            )
        
        # Check if user has uploaded resume
        if not hasattr(current_user, 'resume') or not current_user.resume:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume must be uploaded before enabling scheduler"
            )
        
        # Update user preferences
        user_preferences = preferences.dict()
        user_preferences['auto_scheduler_enabled'] = True
        
        # Encrypt and store platform credentials securely
        # Note: In production, use proper encryption for credentials
        current_user.preferences = {**(current_user.preferences or {}), **user_preferences}
        db.commit()
        
        # Add user to Celery beat schedule
        success = add_user_to_scheduler(str(current_user.id), user_preferences)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to add user to scheduler"
            )
        
        # Calculate next run time
        next_run = _calculate_next_run(preferences.preferred_search_hour, preferences.search_days)
        
        # Get user's application history for stats
        stats = await _get_user_application_stats(str(current_user.id), db)
        
        scheduler_status = SchedulerStatus(
            enabled=True,
            next_run=next_run,
            last_run=stats.get('last_run'),
            total_jobs_found=stats.get('total_jobs_found', 0),
            total_applications=stats.get('total_applications', 0),
            success_rate=stats.get('success_rate', 0.0),
            preferences=preferences
        )
        
        logger.info(f"Enabled scheduler for user {current_user.id}")
        
        return scheduler_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to enable scheduler for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to enable scheduler"
        )

@router.post("/disable")
async def disable_scheduler(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Disable the auto-scheduler for the current user.
    """
    try:
        # Update user preferences
        if current_user.preferences:
            current_user.preferences['auto_scheduler_enabled'] = False
            db.commit()
        
        # Remove user from Celery beat schedule
        success = remove_user_from_scheduler(str(current_user.id))
        
        if not success:
            logger.warning(f"User {current_user.id} was not found in scheduler")
        
        logger.info(f"Disabled scheduler for user {current_user.id}")
        
        return {"message": "Scheduler disabled successfully"}
        
    except Exception as e:
        logger.error(f"Failed to disable scheduler for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disable scheduler"
        )

@router.put("/preferences", response_model=SchedulerStatus)
async def update_scheduler_preferences(
    preferences: SchedulerPreferences,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Update scheduler preferences for the current user.
    """
    try:
        # Update user preferences
        user_preferences = preferences.dict()
        current_user.preferences = {**(current_user.preferences or {}), **user_preferences}
        db.commit()
        
        # Update Celery beat schedule if enabled
        if preferences.auto_scheduler_enabled:
            success = update_user_schedule(str(current_user.id), user_preferences)
            
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to update scheduler"
                )
        
        # Calculate next run time
        next_run = _calculate_next_run(preferences.preferred_search_hour, preferences.search_days)
        
        # Get updated stats
        stats = await _get_user_application_stats(str(current_user.id), db)
        
        scheduler_status = SchedulerStatus(
            enabled=preferences.auto_scheduler_enabled,
            next_run=next_run if preferences.auto_scheduler_enabled else None,
            last_run=stats.get('last_run'),
            total_jobs_found=stats.get('total_jobs_found', 0),
            total_applications=stats.get('total_applications', 0),
            success_rate=stats.get('success_rate', 0.0),
            preferences=preferences
        )
        
        logger.info(f"Updated scheduler preferences for user {current_user.id}")
        
        return scheduler_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update scheduler preferences for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update preferences"
        )

@router.get("/status", response_model=SchedulerStatus)
async def get_scheduler_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Get current scheduler status for the user.
    """
    try:
        preferences = current_user.preferences or {}
        enabled = preferences.get('auto_scheduler_enabled', False)
        
        # Get application stats
        stats = await _get_user_application_stats(str(current_user.id), db)
        
        # Calculate next run if enabled
        next_run = None
        if enabled:
            search_hour = preferences.get('preferred_search_hour', 6)
            search_days = preferences.get('search_days', [0, 1, 2, 3, 4])
            next_run = _calculate_next_run(search_hour, search_days)
        
        # Convert preferences to model
        scheduler_preferences = None
        if preferences:
            try:
                scheduler_preferences = SchedulerPreferences(**preferences)
            except Exception as e:
                logger.warning(f"Failed to parse preferences for user {current_user.id}: {e}")
        
        scheduler_status = SchedulerStatus(
            enabled=enabled,
            next_run=next_run,
            last_run=stats.get('last_run'),
            total_jobs_found=stats.get('total_jobs_found', 0),
            total_applications=stats.get('total_applications', 0),
            success_rate=stats.get('success_rate', 0.0),
            preferences=scheduler_preferences
        )
        
        return scheduler_status
        
    except Exception as e:
        logger.error(f"Failed to get scheduler status for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get scheduler status"
        )

# Session Management Endpoints

@router.post("/run-now")
async def run_scheduler_now(
    background_tasks: BackgroundTasks,
    max_applications: int = Query(25, ge=1, le=50),
    current_user: User = Depends(get_current_active_user)
):
    """
    Trigger an immediate scheduler run for the current user.
    """
    try:
        # Check if user has scheduler enabled
        preferences = current_user.preferences or {}
        if not preferences.get('auto_scheduler_enabled', False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Scheduler must be enabled to run manually"
            )
        
        # Start background task
        task = run_user_job_search.delay(str(current_user.id), max_applications)
        
        logger.info(f"Started manual scheduler run for user {current_user.id}: {task.id}")
        
        return {
            "message": "Scheduler run started",
            "task_id": task.id,
            "max_applications": max_applications
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start manual scheduler run for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start scheduler run"
        )

@router.get("/sessions", response_model=List[SessionInfo])
async def get_user_sessions(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Get user's scheduler session history.
    """
    try:
        # Query user's job applications grouped by session
        sessions_query = db.query(
            JobApplication.session_id,
            func.min(JobApplication.applied_at).label('started_at'),
            func.max(JobApplication.applied_at).label('completed_at'),
            func.count(JobApplication.id).label('total_jobs'),
            func.sum(func.case([(JobApplication.status == ApplicationStatus.APPLIED, 1)], else_=0)).label('successful'),
            func.sum(func.case([(JobApplication.status == ApplicationStatus.FAILED, 1)], else_=0)).label('failed'),
            func.sum(func.case([(JobApplication.status == ApplicationStatus.SKIPPED, 1)], else_=0)).label('skipped')
        ).filter(
            and_(
                JobApplication.user_id == current_user.id,
                JobApplication.session_id.isnot(None)
            )
        ).group_by(JobApplication.session_id).order_by(desc(func.min(JobApplication.applied_at))).offset(offset).limit(limit)
        
        sessions = sessions_query.all()
        
        session_info_list = []
        for session in sessions:
            success_rate = (session.successful / session.total_jobs * 100) if session.total_jobs > 0 else 0
            
            session_info = SessionInfo(
                session_id=session.session_id,
                user_id=str(current_user.id),
                started_at=session.started_at,
                completed_at=session.completed_at,
                status="completed",
                jobs_found=session.total_jobs,
                jobs_applied=session.successful,
                jobs_failed=session.failed,
                jobs_skipped=session.skipped,
                success_rate=round(success_rate, 1)
            )
            
            session_info_list.append(session_info)
        
        return session_info_list
        
    except Exception as e:
        logger.error(f"Failed to get sessions for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session history"
        )

@router.get("/insights", response_model=SchedulerInsights)
async def get_user_insights(
    period_days: int = Query(30, ge=7, le=365),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get personalized insights for the user's scheduler activity.
    """
    try:
        # Start background task to generate insights
        task = generate_user_insights.delay(str(current_user.id), period_days)
        
        # Wait for task completion (with timeout)
        result = task.get(timeout=30)
        
        if result.get('status') == 'no_data':
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No application data found for the last {period_days} days"
            )
        
        insights = SchedulerInsights(**result)
        
        return insights
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get insights for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate insights"
        )

# Task Management Endpoints

@router.get("/tasks/{task_id}", response_model=TaskStatus)
async def get_task_status_endpoint(
    task_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get status of a specific task.
    """
    try:
        task_info = get_task_status(task_id)
        
        return TaskStatus(
            task_id=task_info['task_id'],
            status=task_info['status'],
            result=task_info['result'],
            traceback=task_info['traceback'],
            date_done=datetime.fromisoformat(task_info['date_done']) if task_info['date_done'] else None
        )
        
    except Exception as e:
        logger.error(f"Failed to get task status for {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get task status"
        )

@router.post("/tasks/{task_id}/cancel")
async def cancel_task_endpoint(
    task_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Cancel a running task.
    """
    try:
        success = cancel_task(task_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to cancel task"
            )
        
        return {"message": "Task cancelled successfully", "task_id": task_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel task"
        )

# Admin Endpoints

@router.get("/admin/overview", response_model=AdminSchedulerOverview)
async def get_admin_scheduler_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_database)
):
    """
    Get comprehensive scheduler overview for administrators.
    """
    verify_admin_access(current_user)
    
    try:
        # Get scheduler stats
        stats = get_scheduler_stats()
        
        # Get daily application stats
        today = datetime.utcnow().date()
        daily_applications = db.query(func.count(JobApplication.id)).filter(
            and_(
                func.date(JobApplication.applied_at) == today,
                JobApplication.status == ApplicationStatus.APPLIED
            )
        ).scalar()
        
        # Calculate overall success rate
        total_apps = db.query(func.count(JobApplication.id)).scalar()
        successful_apps = db.query(func.count(JobApplication.id)).filter(
            JobApplication.status == ApplicationStatus.APPLIED
        ).scalar()
        
        success_rate = (successful_apps / total_apps * 100) if total_apps > 0 else 0
        
        # Get top performing users
        top_users_query = db.query(
            JobApplication.user_id,
            func.count(JobApplication.id).label('total_apps'),
            func.sum(func.case([(JobApplication.status == ApplicationStatus.APPLIED, 1)], else_=0)).label('successful')
        ).group_by(JobApplication.user_id).order_by(desc('successful')).limit(5)
        
        top_users = [
            {
                "user_id": user.user_id,
                "total_applications": user.total_apps,
                "successful_applications": user.successful,
                "success_rate": round((user.successful / user.total_apps * 100), 1) if user.total_apps > 0 else 0
            }
            for user in top_users_query.all()
        ]
        
        # Get recent errors (placeholder - would need error tracking)
        recent_errors = []
        
        overview = AdminSchedulerOverview(
            total_users=stats['total_users'],
            active_schedulers=stats['active_user_schedulers'],
            total_scheduled_tasks=stats['total_scheduled_tasks'],
            system_tasks=stats['system_tasks'],
            scheduler_status=stats['scheduler_status'],
            daily_applications=daily_applications,
            success_rate=round(success_rate, 1),
            top_performing_users=top_users,
            recent_errors=recent_errors
        )
        
        return overview
        
    except Exception as e:
        logger.error(f"Failed to get admin scheduler overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get scheduler overview"
        )

@router.get("/admin/users", response_model=List[Dict[str, Any]])
async def get_all_user_schedulers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_database)
):
    """
    Get all user schedulers for administrative monitoring.
    """
    verify_admin_access(current_user)
    
    try:
        active_schedulers = get_active_schedulers()
        
        user_schedulers = []
        for user_id, schedule_info in active_schedulers.items():
            # Get user info
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user_schedulers.append({
                    "user_id": user_id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "schedule": str(schedule_info['schedule']),
                    "max_applications": schedule_info['max_applications'],
                    "next_run": schedule_info['next_run'],
                    "is_active": user.is_active
                })
        
        return user_schedulers
        
    except Exception as e:
        logger.error(f"Failed to get all user schedulers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user schedulers"
        )

@router.post("/admin/health-check")
async def run_health_check(
    current_user: User = Depends(get_current_user)
):
    """
    Run a health check on the scheduler system.
    """
    verify_admin_access(current_user)
    
    try:
        task = check_session_health.delay()
        
        return {
            "message": "Health check started",
            "task_id": task.id
        }
        
    except Exception as e:
        logger.error(f"Failed to start health check: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start health check"
        )

# Helper Functions

def _calculate_next_run(hour: int, days: List[int]) -> datetime:
    """Calculate the next run time based on preferences."""
    now = datetime.utcnow()
    current_weekday = now.weekday()
    
    # Convert Monday=0 to Sunday=0 format
    current_day = (current_weekday + 1) % 7
    
    # Find next scheduled day
    next_day = None
    for day in sorted(days):
        if day > current_day or (day == current_day and now.hour < hour):
            next_day = day
            break
    
    if next_day is None:
        # Next run is next week
        next_day = min(days)
        days_until_next = (7 - current_day) + next_day
    else:
        days_until_next = next_day - current_day
    
    next_run = now.replace(hour=hour, minute=0, second=0, microsecond=0) + timedelta(days=days_until_next)
    
    return next_run

async def _get_user_application_stats(user_id: str, db: Session) -> Dict[str, Any]:
    """Get application statistics for a user."""
    try:
        # Get total applications
        total_applications = db.query(func.count(JobApplication.id)).filter(
            JobApplication.user_id == user_id
        ).scalar()
        
        # Get successful applications
        successful_applications = db.query(func.count(JobApplication.id)).filter(
            and_(
                JobApplication.user_id == user_id,
                JobApplication.status == ApplicationStatus.APPLIED
            )
        ).scalar()
        
        # Get last run
        last_application = db.query(JobApplication).filter(
            JobApplication.user_id == user_id
        ).order_by(desc(JobApplication.applied_at)).first()
        
        last_run = last_application.applied_at if last_application else None
        
        # Calculate success rate
        success_rate = (successful_applications / total_applications * 100) if total_applications > 0 else 0
        
        return {
            "total_applications": total_applications,
            "successful_applications": successful_applications,
            "success_rate": round(success_rate, 1),
            "last_run": last_run,
            "total_jobs_found": total_applications  # Approximation
        }
        
    except Exception as e:
        logger.error(f"Failed to get user application stats: {e}")
        return {
            "total_applications": 0,
            "successful_applications": 0,
            "success_rate": 0.0,
            "last_run": None,
            "total_jobs_found": 0
        } 