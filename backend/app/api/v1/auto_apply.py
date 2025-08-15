"""
Auto-Apply API Endpoints for JobGenie.

This module provides secure FastAPI endpoints for the auto-apply functionality,
including job application automation, session management, progress tracking,
and comprehensive security measures.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_current_active_user, get_database
from app.core.security import verify_admin_access
from app.models.user import User
from app.models.jobs import JobApplication, ApplicationStatus
from app.agents.auto_apply_agent import (
    auto_apply_to_jobs, 
    AutoApplySession, 
    JobPlatform,
    ApplicationStatus as AgentApplicationStatus
)
from app.services.resume_service import get_user_resume_path, verify_resume_exists
from app.services.rate_limiting import check_rate_limit, RateLimitType
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)
router = APIRouter(prefix="/auto-apply", tags=["AutoApply"])

# Security
security = HTTPBearer()

# Request/Response Models
class JobApplicationRequest(BaseModel):
    """Individual job application request."""
    id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=200)
    company: str = Field(..., min_length=1, max_length=100)
    location: str = Field(..., max_length=100)
    url: str = Field(..., regex=r'^https?://.+')
    description: str = Field(..., min_length=10)
    platform: JobPlatform = JobPlatform.GENERIC
    salary_range: Optional[str] = Field(None, max_length=50)
    job_type: Optional[str] = Field(None, max_length=50)
    experience_level: Optional[str] = Field(None, max_length=50)
    remote_friendly: bool = False
    custom_cover_letter: Optional[str] = Field(None, max_length=2000)
    
    @validator('url')
    def validate_url(cls, v):
        """Validate job URL is from supported platforms."""
        supported_domains = [
            'linkedin.com', 'indeed.com', 'glassdoor.com', 
            'monster.com', 'ziprecruiter.com', 'dice.com',
            'stackoverflow.com', 'angel.co', 'wellfound.com'
        ]
        
        if not any(domain in v.lower() for domain in supported_domains):
            logger.warning(f"Potentially unsupported job platform: {v}")
        
        return v

class CredentialsRequest(BaseModel):
    """User credentials for job platforms."""
    email: str = Field(..., regex=r'^[^@]+@[^@]+\.[^@]+$')
    password: str = Field(..., min_length=6, max_length=100)
    platform_specific: Optional[Dict[str, str]] = Field(default_factory=dict)
    
    class Config:
        # Don't log passwords
        exclude = {'password'}

class AutoApplyRequest(BaseModel):
    """Complete auto-apply request."""
    jobs: List[JobApplicationRequest] = Field(..., min_items=1, max_items=50)
    credentials: CredentialsRequest
    settings: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    @validator('jobs')
    def validate_job_count(cls, v):
        """Validate job count limits."""
        if len(v) > 50:
            raise ValueError("Cannot apply to more than 50 jobs in a single session")
        return v

class ApplicationResult(BaseModel):
    """Result of a single job application."""
    job_id: str
    job_title: str
    company: str
    job_url: str
    platform: JobPlatform
    status: AgentApplicationStatus
    applied_at: Optional[datetime] = None
    error_message: Optional[str] = None
    application_id: Optional[str] = None
    time_taken: Optional[float] = None

class SessionStatus(BaseModel):
    """Auto-apply session status."""
    session_id: str
    user_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    job_count: int
    completed_count: int
    successful_count: int
    failed_count: int
    skipped_count: int
    results: List[ApplicationResult] = Field(default_factory=list)
    
class SessionSummary(BaseModel):
    """Summary of auto-apply sessions."""
    total_sessions: int
    active_sessions: int
    total_applications: int
    successful_applications: int
    failed_applications: int
    average_success_rate: float
    last_session_date: Optional[datetime] = None

# Rate limiting configuration
AUTO_APPLY_RATE_LIMITS = {
    "hourly": 100,  # 100 applications per hour
    "daily": 500,   # 500 applications per day
    "session": 50   # 50 applications per session
}

# Background task storage (in production, use Redis or database)
active_sessions: Dict[str, AutoApplySession] = {}

@router.post("/start", response_model=SessionStatus)
async def start_auto_apply(
    request: AutoApplyRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Start a new auto-apply session.
    
    This endpoint initiates an automated job application process for the provided
    job listings using the user's credentials and resume.
    """
    try:
        # Security and validation checks
        await _validate_auto_apply_request(request, current_user, db)
        
        # Rate limiting
        await _check_rate_limits(current_user.id, len(request.jobs))
        
        # Verify user has a resume
        resume_path = await get_user_resume_path(current_user.id)
        if not resume_path or not await verify_resume_exists(resume_path):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No resume found. Please upload a resume before using auto-apply."
            )
        
        # Build user profile
        user_profile = await _build_user_profile(current_user, resume_path, db)
        
        # Convert request to internal format
        job_list = [job.dict() for job in request.jobs]
        credentials = request.credentials.dict()
        
        # Create initial session response
        session_response = SessionStatus(
            session_id="pending",
            user_id=str(current_user.id),
            status="starting",
            started_at=datetime.utcnow(),
            job_count=len(request.jobs),
            completed_count=0,
            successful_count=0,
            failed_count=0,
            skipped_count=0
        )
        
        # Start background task
        background_tasks.add_task(
            _execute_auto_apply_session,
            job_list,
            credentials,
            str(current_user.id),
            user_profile,
            request.settings
        )
        
        logger.info(f"Started auto-apply session for user {current_user.id} with {len(request.jobs)} jobs")
        
        return session_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start auto-apply session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start auto-apply session. Please try again."
        )

@router.get("/sessions", response_model=List[SessionStatus])
async def get_user_sessions(
    limit: int = 10,
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Get user's auto-apply sessions.
    
    Returns a list of the user's auto-apply sessions with their status and results.
    """
    try:
        # Get sessions from database (in production)
        # For now, return active sessions from memory
        user_sessions = [
            session for session in active_sessions.values() 
            if session.user_id == str(current_user.id)
        ]
        
        # Convert to response format
        session_responses = []
        for session in user_sessions[offset:offset + limit]:
            session_responses.append(SessionStatus(
                session_id=session.session_id,
                user_id=session.user_id,
                status=session.status,
                started_at=session.started_at,
                job_count=session.job_count,
                completed_count=session.completed_count,
                successful_count=session.successful_count,
                failed_count=session.failed_count,
                skipped_count=session.skipped_count,
                results=[
                    ApplicationResult(
                        job_id=result.job_id,
                        job_title=result.job_title,
                        company=result.company,
                        job_url=result.job_url,
                        platform=result.platform,
                        status=result.status,
                        applied_at=result.applied_at,
                        error_message=result.error_message,
                        application_id=result.application_id,
                        time_taken=result.time_taken
                    ) for result in session.results
                ]
            ))
        
        return session_responses
        
    except Exception as e:
        logger.error(f"Failed to get user sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve sessions"
        )

@router.get("/sessions/{session_id}", response_model=SessionStatus)
async def get_session_status(
    session_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get status of a specific auto-apply session.
    
    Returns detailed information about the session including progress and results.
    """
    try:
        session = active_sessions.get(session_id)
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        if session.user_id != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        return SessionStatus(
            session_id=session.session_id,
            user_id=session.user_id,
            status=session.status,
            started_at=session.started_at,
            job_count=session.job_count,
            completed_count=session.completed_count,
            successful_count=session.successful_count,
            failed_count=session.failed_count,
            skipped_count=session.skipped_count,
            results=[
                ApplicationResult(
                    job_id=result.job_id,
                    job_title=result.job_title,
                    company=result.company,
                    job_url=result.job_url,
                    platform=result.platform,
                    status=result.status,
                    applied_at=result.applied_at,
                    error_message=result.error_message,
                    application_id=result.application_id,
                    time_taken=result.time_taken
                ) for result in session.results
            ]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve session status"
        )

@router.post("/sessions/{session_id}/stop")
async def stop_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Stop a running auto-apply session.
    
    Gracefully stops the automation process and returns current results.
    """
    try:
        session = active_sessions.get(session_id)
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        if session.user_id != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        if session.status == "running":
            session.status = "stopped"
            logger.info(f"Stopped auto-apply session {session_id} by user request")
        
        return {"message": "Session stopped successfully", "session_id": session_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to stop session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stop session"
        )

@router.get("/summary", response_model=SessionSummary)
async def get_user_summary(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """
    Get user's auto-apply summary statistics.
    
    Returns overall statistics about the user's auto-apply usage.
    """
    try:
        # In production, query from database
        user_sessions = [
            session for session in active_sessions.values() 
            if session.user_id == str(current_user.id)
        ]
        
        total_sessions = len(user_sessions)
        active_sessions_count = len([s for s in user_sessions if s.status == "running"])
        total_applications = sum(s.completed_count for s in user_sessions)
        successful_applications = sum(s.successful_count for s in user_sessions)
        
        success_rate = (
            successful_applications / total_applications 
            if total_applications > 0 else 0.0
        )
        
        last_session_date = (
            max(s.started_at for s in user_sessions) 
            if user_sessions else None
        )
        
        return SessionSummary(
            total_sessions=total_sessions,
            active_sessions=active_sessions_count,
            total_applications=total_applications,
            successful_applications=successful_applications,
            failed_applications=sum(s.failed_count for s in user_sessions),
            average_success_rate=success_rate,
            last_session_date=last_session_date
        )
        
    except Exception as e:
        logger.error(f"Failed to get user summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve summary"
        )

# Admin endpoints
@router.get("/admin/sessions", response_model=List[SessionStatus])
async def get_all_sessions(
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_database)
):
    """
    Get all auto-apply sessions (admin only).
    
    Returns all sessions across all users for administrative monitoring.
    """
    # Verify admin access
    verify_admin_access(current_user)
    
    try:
        # Return all active sessions
        all_sessions = list(active_sessions.values())[offset:offset + limit]
        
        session_responses = []
        for session in all_sessions:
            session_responses.append(SessionStatus(
                session_id=session.session_id,
                user_id=session.user_id,
                status=session.status,
                started_at=session.started_at,
                job_count=session.job_count,
                completed_count=session.completed_count,
                successful_count=session.successful_count,
                failed_count=session.failed_count,
                skipped_count=session.skipped_count,
                results=[]  # Don't include detailed results for admin view
            ))
        
        return session_responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get all sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve sessions"
        )

# Helper functions
async def _validate_auto_apply_request(
    request: AutoApplyRequest, 
    user: User, 
    db: Session
):
    """Validate auto-apply request."""
    
    # Check if user account is in good standing
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not active"
        )
    
    # Validate job URLs
    for job in request.jobs:
        if not job.url.startswith(('http://', 'https://')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid job URL: {job.url}"
            )
    
    # Check for duplicate jobs in request
    job_urls = [job.url for job in request.jobs]
    if len(job_urls) != len(set(job_urls)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate job URLs found in request"
        )

async def _check_rate_limits(user_id: int, job_count: int):
    """Check rate limits for auto-apply."""
    
    # Check session limit
    if job_count > AUTO_APPLY_RATE_LIMITS["session"]:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many jobs in single session. Maximum: {AUTO_APPLY_RATE_LIMITS['session']}"
        )
    
    # Check hourly and daily limits (implement with Redis in production)
    # For now, just check active sessions
    user_active_sessions = [
        s for s in active_sessions.values() 
        if s.user_id == str(user_id) and s.status == "running"
    ]
    
    if len(user_active_sessions) > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Already have an active auto-apply session"
        )

async def _build_user_profile(user: User, resume_path: str, db: Session) -> dict:
    """Build user profile for auto-apply."""
    
    # In production, extract this from user's resume and profile
    return {
        "user_id": str(user.id),
        "email": user.email,
        "full_name": user.full_name or "",
        "resume_path": resume_path,
        "skills": [],  # Extract from resume
        "years_experience": 0,  # Calculate from resume
        "preferred_locations": [],
        "preferred_salary_range": "",
        "preferred_job_types": [],
        "work_authorization": True
    }

async def _execute_auto_apply_session(
    job_list: List[dict],
    credentials: dict,
    user_id: str,
    user_profile: dict,
    settings: dict
):
    """Execute auto-apply session in background."""
    try:
        logger.info(f"Starting auto-apply background task for user {user_id}")
        
        # Execute the auto-apply process
        session = await auto_apply_to_jobs(
            job_list=job_list,
            credentials=credentials,
            user_id=user_id,
            user_profile=user_profile
        )
        
        # Store session in memory (use database in production)
        active_sessions[session.session_id] = session
        
        logger.info(f"Completed auto-apply session {session.session_id}")
        
    except Exception as e:
        logger.error(f"Auto-apply background task failed: {e}")
        # Create failed session record
        failed_session = AutoApplySession(
            session_id=str(UUID()),
            user_id=user_id,
            started_at=datetime.utcnow(),
            job_count=len(job_list),
            status="failed"
        )
        active_sessions[failed_session.session_id] = failed_session 