"""
Scheduler Control API Endpoints for JobGenie Backend.

This module provides comprehensive scheduler control functionality including:
- Start/pause/resume scheduler operations with database persistence
- User scheduler status management and tracking
- Session monitoring and analytics
- Real-time status updates and notifications
- Admin oversight capabilities
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, status
from sqlmodel import Session, select, and_, or_, func
from pydantic import BaseModel

from app.core.dependencies import get_current_user, get_current_active_user
from app.core.database import get_session
from app.core.celery_worker import (
    celery_app, 
    add_user_to_scheduler, 
    remove_user_from_scheduler,
    update_user_schedule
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
    SchedulerControlResponse
)
from app.core.logging import get_logger, log_user_action
from app.realtime.notifications import push_notification

logger = get_logger(__name__)
router = APIRouter(prefix="/scheduler", tags=["Scheduler Control"])


# Simple response models for basic operations
class SimpleStatusResponse(BaseModel):
    """Simple status response for basic scheduler operations."""
    active: bool
    status: str
    message: str
    next_run_at: Optional[datetime] = None


class SimpleControlResponse(BaseModel):
    """Simple control response for start/pause operations."""
    message: str
    active: bool
    status: str


# =============================================================================
# SCHEDULER CONTROL ENDPOINTS
# =============================================================================

@router.post("/start", response_model=SimpleControlResponse)
async def start_scheduler(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Start the scheduler for the current user.
    
    This will enable daily automated job search and application.
    """
    try:
        user_id = str(current_user.id)
        
        # Get or create scheduler status
        scheduler_status = db.exec(
            select(UserSchedulerStatus).where(UserSchedulerStatus.user_id == user_id)
        ).first()
        
        if not scheduler_status:
            # Create new scheduler status with default preferences
            scheduler_status = UserSchedulerStatus(
                user_id=user_id,
                status=SchedulerStatus.ACTIVE,
                enabled=True,
                paused_by_user=False,
                preferred_search_hour=6,  # 6 AM UTC
                search_days=[1, 2, 3, 4, 5],  # Monday to Friday
                max_daily_applications=25,
                job_keywords=["software developer", "engineer"],
                preferred_locations=["Remote", "United States"],
                enabled_platforms=[PlatformType.LINKEDIN, PlatformType.INDEED]
            )
            db.add(scheduler_status)
        else:
            # Update existing status
            scheduler_status.status = SchedulerStatus.ACTIVE
            scheduler_status.enabled = True
            scheduler_status.paused_by_user = False
            scheduler_status.updated_at = datetime.utcnow()
        
        # Calculate next run time
        next_run = scheduler_status.calculate_next_run()
        scheduler_status.next_run_at = next_run
        
        # Save to database
        db.commit()
        db.refresh(scheduler_status)
        
        # Add to Celery beat schedule
        preferences = {
            "auto_scheduler_enabled": True,
            "preferred_search_hour": scheduler_status.preferred_search_hour,
            "search_days": scheduler_status.search_days,
            "max_daily_applications": scheduler_status.max_daily_applications,
            "job_keywords": scheduler_status.job_keywords,
            "preferred_locations": scheduler_status.preferred_locations,
            "enabled_platforms": [p.value for p in scheduler_status.enabled_platforms]
        }
        
        success = add_user_to_scheduler(user_id, preferences)
        
        if not success:
            scheduler_status.status = SchedulerStatus.ERROR
            scheduler_status.last_error = "Failed to add user to Celery scheduler"
            scheduler_status.last_error_at = datetime.utcnow()
            db.commit()
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to start scheduler. Please try again."
            )
        
        # Log user action
        log_user_action(
            "scheduler_started",
            user_id=user_id,
            next_run=next_run.isoformat() if next_run else None
        )
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            user_id,
            {
                "type": "scheduler_started",
                "title": "Scheduler Started",
                "message": f"Your daily job search is now active. Next run: {next_run.strftime('%Y-%m-%d %H:%M UTC') if next_run else 'TBD'}",
                "next_run": next_run.isoformat() if next_run else None
            }
        )
        
        logger.info(f"Started scheduler for user {user_id}, next run: {next_run}")
        
        return SimpleControlResponse(
            message="Scheduler started successfully",
            active=True,
            status="active"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting scheduler for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start scheduler"
        )


@router.post("/pause", response_model=SimpleControlResponse)
async def pause_scheduler(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Pause the scheduler for the current user.
    
    This will stop automated job search until resumed.
    """
    try:
        user_id = str(current_user.id)
        
        # Get scheduler status
        scheduler_status = db.exec(
            select(UserSchedulerStatus).where(UserSchedulerStatus.user_id == user_id)
        ).first()
        
        if not scheduler_status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduler not found. Please start the scheduler first."
            )
        
        # Update status
        scheduler_status.status = SchedulerStatus.PAUSED
        scheduler_status.enabled = False
        scheduler_status.paused_by_user = True
        scheduler_status.next_run_at = None
        scheduler_status.updated_at = datetime.utcnow()
        
        # Save to database
        db.commit()
        
        # Remove from Celery beat schedule
        success = remove_user_from_scheduler(user_id)
        
        if not success:
            logger.warning(f"User {user_id} was not found in Celery scheduler")
        
        # Log user action
        log_user_action(
            "scheduler_paused",
            user_id=user_id,
            paused_by_user=True
        )
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            user_id,
            {
                "type": "scheduler_paused",
                "title": "Scheduler Paused",
                "message": "Your daily job search has been paused. You can resume it anytime.",
                "paused_by_user": True
            }
        )
        
        logger.info(f"Paused scheduler for user {user_id}")
        
        return SimpleControlResponse(
            message="Scheduler paused successfully",
            active=False,
            status="paused"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing scheduler for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to pause scheduler"
        )


@router.post("/resume", response_model=SimpleControlResponse)
async def resume_scheduler(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Resume a paused scheduler for the current user.
    
    This will restart automated job search with existing preferences.
    """
    try:
        user_id = str(current_user.id)
        
        # Get scheduler status
        scheduler_status = db.exec(
            select(UserSchedulerStatus).where(UserSchedulerStatus.user_id == user_id)
        ).first()
        
        if not scheduler_status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduler not found. Please start the scheduler first."
            )
        
        if scheduler_status.status != SchedulerStatus.PAUSED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Scheduler is not paused. Current status: {scheduler_status.status.value}"
            )
        
        # Update status
        scheduler_status.status = SchedulerStatus.ACTIVE
        scheduler_status.enabled = True
        scheduler_status.paused_by_user = False
        scheduler_status.updated_at = datetime.utcnow()
        
        # Calculate next run time
        next_run = scheduler_status.calculate_next_run()
        scheduler_status.next_run_at = next_run
        
        # Save to database
        db.commit()
        db.refresh(scheduler_status)
        
        # Add back to Celery beat schedule
        preferences = {
            "auto_scheduler_enabled": True,
            "preferred_search_hour": scheduler_status.preferred_search_hour,
            "search_days": scheduler_status.search_days,
            "max_daily_applications": scheduler_status.max_daily_applications,
            "job_keywords": scheduler_status.job_keywords,
            "preferred_locations": scheduler_status.preferred_locations,
            "enabled_platforms": [p.value for p in scheduler_status.enabled_platforms]
        }
        
        success = add_user_to_scheduler(user_id, preferences)
        
        if not success:
            scheduler_status.status = SchedulerStatus.ERROR
            scheduler_status.last_error = "Failed to add user back to Celery scheduler"
            scheduler_status.last_error_at = datetime.utcnow()
            db.commit()
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to resume scheduler. Please try again."
            )
        
        # Log user action
        log_user_action(
            "scheduler_resumed",
            user_id=user_id,
            next_run=next_run.isoformat() if next_run else None
        )
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            user_id,
            {
                "type": "scheduler_resumed",
                "title": "Scheduler Resumed",
                "message": f"Your daily job search has been resumed. Next run: {next_run.strftime('%Y-%m-%d %H:%M UTC') if next_run else 'TBD'}",
                "next_run": next_run.isoformat() if next_run else None
            }
        )
        
        logger.info(f"Resumed scheduler for user {user_id}, next run: {next_run}")
        
        return SimpleControlResponse(
            message="Scheduler resumed successfully",
            active=True,
            status="active"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming scheduler for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resume scheduler"
        )


@router.get("/status", response_model=SimpleStatusResponse)
async def get_scheduler_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get the current scheduler status for the user.
    
    Returns whether the scheduler is active, paused, or disabled.
    """
    try:
        user_id = str(current_user.id)
        
        # Get scheduler status from database
        scheduler_status = db.exec(
            select(UserSchedulerStatus).where(UserSchedulerStatus.user_id == user_id)
        ).first()
        
        if not scheduler_status:
            # No scheduler configured yet
            return SimpleStatusResponse(
                active=False,
                status="disabled",
                message="Scheduler not configured. Click 'Start' to enable daily job search.",
                next_run_at=None
            )
        
        # Return current status
        is_active = (scheduler_status.enabled and 
                    scheduler_status.status == SchedulerStatus.ACTIVE)
        
        status_message = {
            SchedulerStatus.ACTIVE: "Scheduler is running. Daily job search is active.",
            SchedulerStatus.PAUSED: "Scheduler is paused. Click 'Resume' to continue job search.",
            SchedulerStatus.DISABLED: "Scheduler is disabled. Click 'Start' to enable daily job search.",
            SchedulerStatus.ERROR: f"Scheduler error: {scheduler_status.last_error or 'Unknown error'}",
            SchedulerStatus.MAINTENANCE: "Scheduler is under maintenance. Please try again later."
        }.get(scheduler_status.status, "Unknown scheduler status")
        
        return SimpleStatusResponse(
            active=is_active,
            status=scheduler_status.status.value,
            message=status_message,
            next_run_at=scheduler_status.next_run_at
        )
        
    except Exception as e:
        logger.error(f"Error getting scheduler status for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get scheduler status"
        )


@router.post("/run-now")
async def run_scheduler_now(
    background_tasks: BackgroundTasks,
    max_applications: int = Query(25, ge=1, le=50, description="Maximum applications to submit"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Trigger an immediate scheduler run for the current user.
    
    This runs the job search and application process immediately,
    regardless of the scheduled time.
    """
    try:
        user_id = str(current_user.id)
        
        # Check if scheduler is configured
        scheduler_status = db.exec(
            select(UserSchedulerStatus).where(UserSchedulerStatus.user_id == user_id)
        ).first()
        
        if not scheduler_status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheduler not configured. Please start the scheduler first."
            )
        
        if scheduler_status.status == SchedulerStatus.DISABLED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Scheduler is disabled. Please start the scheduler first."
            )
        
        # Create a new session record
        session = SchedulerSession(
            user_id=user_id,
            status=SessionStatus.PENDING,
            session_type="manual",
            search_parameters={
                "max_applications": max_applications,
                "triggered_by": "user_request",
                "triggered_at": datetime.utcnow().isoformat()
            }
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Start background task
        task = run_user_job_search.delay(user_id, max_applications)
        
        # Update session with task ID
        session.task_id = task.id
        session.status = SessionStatus.RUNNING
        db.commit()
        
        # Log user action
        log_user_action(
            "scheduler_manual_run",
            user_id=user_id,
            session_id=session.id,
            task_id=task.id,
            max_applications=max_applications
        )
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            user_id,
            {
                "type": "manual_run_started",
                "title": "Manual Job Search Started",
                "message": f"Running job search with up to {max_applications} applications",
                "session_id": session.id,
                "task_id": task.id
            }
        )
        
        logger.info(f"Started manual scheduler run for user {user_id}: {task.id}")
        
        return {
            "message": "Manual job search started",
            "session_id": session.id,
            "task_id": task.id,
            "max_applications": max_applications,
            "status": "running"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting manual run for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start manual job search"
        )


@router.get("/sessions")
async def get_scheduler_sessions(
    limit: int = Query(20, ge=1, le=100, description="Number of sessions to return"),
    offset: int = Query(0, ge=0, description="Number of sessions to skip"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get recent scheduler sessions for the current user.
    
    Returns a list of recent job search sessions with results and statistics.
    """
    try:
        user_id = str(current_user.id)
        
        # Get sessions with pagination
        sessions = db.exec(
            select(SchedulerSession)
            .where(SchedulerSession.user_id == user_id)
            .order_by(SchedulerSession.started_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        
        # Get total count
        total_count = db.exec(
            select(func.count(SchedulerSession.id))
            .where(SchedulerSession.user_id == user_id)
        ).one()
        
        # Convert to dictionaries
        session_data = [session.to_dict() for session in sessions]
        
        return {
            "sessions": session_data,
            "total_count": total_count,
            "page_size": limit,
            "offset": offset,
            "has_more": offset + limit < total_count
        }
        
    except Exception as e:
        logger.error(f"Error getting sessions for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get scheduler sessions"
        )


# =============================================================================
# ADMIN ENDPOINTS
# =============================================================================

@router.get("/admin/users")
async def get_all_user_schedulers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Get all user schedulers for administrative monitoring.
    Requires admin privileges.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        # Get all scheduler statuses with user information
        results = db.exec(
            select(UserSchedulerStatus, User)
            .join(User, UserSchedulerStatus.user_id == User.id)
            .order_by(UserSchedulerStatus.updated_at.desc())
        ).all()
        
        user_schedulers = []
        for scheduler_status, user in results:
            user_schedulers.append({
                "user_id": user.id,
                "email": user.email,
                "username": user.username,
                "status": scheduler_status.status.value,
                "enabled": scheduler_status.enabled,
                "paused_by_user": scheduler_status.paused_by_user,
                "next_run_at": scheduler_status.next_run_at.isoformat() if scheduler_status.next_run_at else None,
                "last_run_at": scheduler_status.last_run_at.isoformat() if scheduler_status.last_run_at else None,
                "total_runs": scheduler_status.total_runs,
                "success_rate": scheduler_status.success_rate,
                "total_applications": scheduler_status.total_applications,
                "last_error": scheduler_status.last_error,
                "is_user_active": user.is_active,
                "created_at": scheduler_status.created_at.isoformat(),
                "updated_at": scheduler_status.updated_at.isoformat() if scheduler_status.updated_at else None
            })
        
        return {
            "schedulers": user_schedulers,
            "total_count": len(user_schedulers),
            "active_count": len([s for s in user_schedulers if s["enabled"]]),
            "paused_count": len([s for s in user_schedulers if s["status"] == "paused"]),
            "error_count": len([s for s in user_schedulers if s["status"] == "error"])
        }
        
    except Exception as e:
        logger.error(f"Error getting all user schedulers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user schedulers"
        )


# Export router
__all__ = ["router"] 