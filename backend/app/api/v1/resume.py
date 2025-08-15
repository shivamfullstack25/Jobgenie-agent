"""
Resume API endpoints for CRUD operations and AI features.

This module handles all resume-related operations including upload, 
retrieval, and AI-powered features like insights, cover letters, and job matching.
"""

import logging
from typing import List, Optional, Dict, Any
from fastapi import (
    APIRouter, 
    Depends, 
    HTTPException, 
    File, 
    UploadFile, 
    status,
    BackgroundTasks
)
from fastapi.responses import JSONResponse
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.models.resume import Resume, ResumeCreate, ResumeResponse
from app.services.resume_parser import ResumeParserService
from app.services.resume_analyzer import ResumeAnalyzerService
from app.agents.job_fetching_agent import fetch_and_rank_jobs
from app.realtime.notifications import push_notification
from app.schemas.resume import (
    ResumeUploadResponse,
    ResumeInsightsResponse,
    CoverLetterRequest,
    CoverLetterResponse,
    JobMatchingRequest,
    JobMatchingResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> ResumeUploadResponse:
    """
    Upload and parse a resume file.
    
    Supports PDF, DOCX, DOC, and TXT formats.
    Maximum file size: 5MB.
    """
    try:
        # Initialize parser service
        parser_service = ResumeParserService()
        
        # Validate and parse the uploaded file
        parse_result = await parser_service.parse_uploaded_file(file, current_user.id)
        
        # Create resume record in database
        resume_data = ResumeCreate(
            user_id=current_user.id,
            filename=parse_result["filename"],
            file_path=parse_result["file_path"],
            file_size=parse_result["file_size"],
            file_type=parse_result["file_type"],
            checksum=parse_result["checksum"],
            metadata=parse_result["metadata"],
            parsed=parse_result["parsed"],
            cached=parse_result["cached"]
        )
        
        resume = Resume.from_orm(resume_data)
        db.add(resume)
        db.commit()
        db.refresh(resume)
        
        # Send background notification
        background_tasks.add_task(
            push_notification,
            current_user.id,
            {
                "type": "resume_upload",
                "title": "Resume Uploaded Successfully",
                "message": f"Your resume '{parse_result['filename']}' has been processed.",
                "resume_id": resume.id
            }
        )
        
        logger.info(f"Resume uploaded successfully for user {current_user.id}: {resume.id}")
        
        return ResumeUploadResponse(
            id=resume.id,
            filename=resume.filename,
            parsed=resume.parsed,
            cached=parse_result["cached"],
            duplicate=parse_result.get("duplicate", False),
            message="Resume uploaded and processed successfully"
        )
        
    except Exception as e:
        logger.error(f"Error uploading resume for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to upload resume: {str(e)}"
        )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> ResumeResponse:
    """Get resume details by ID."""
    resume = db.get(Resume, resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Check ownership
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resume"
        )
    
    return ResumeResponse.from_orm(resume)


@router.get("/", response_model=List[ResumeResponse])
async def list_resumes(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session),
    skip: int = 0,
    limit: int = 100
) -> List[ResumeResponse]:
    """List all resumes for the current user."""
    statement = (
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    
    resumes = db.exec(statement).all()
    return [ResumeResponse.from_orm(resume) for resume in resumes]


@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> JSONResponse:
    """Delete a resume."""
    resume = db.get(Resume, resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Check ownership
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this resume"
        )
    
    # Delete file and database record
    try:
        parser_service = ResumeParserService()
        await parser_service.delete_resume_file(resume.file_path)
        
        db.delete(resume)
        db.commit()
        
        logger.info(f"Resume {resume_id} deleted by user {current_user.id}")
        
        return JSONResponse(
            content={"message": "Resume deleted successfully"},
            status_code=status.HTTP_200_OK
        )
        
    except Exception as e:
        logger.error(f"Error deleting resume {resume_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete resume"
        )


@router.post("/{resume_id}/insights", response_model=ResumeInsightsResponse)
async def generate_resume_insights(
    resume_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> ResumeInsightsResponse:
    """Generate AI-powered insights for a resume."""
    resume = db.get(Resume, resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Check ownership
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resume"
        )
    
    try:
        # Generate insights using AI service
        analyzer_service = ResumeAnalyzerService()
        insights = await analyzer_service.generate_insights(resume)
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            current_user.id,
            {
                "type": "insights_generated",
                "title": "Resume Insights Ready",
                "message": "Your resume analysis is complete!",
                "resume_id": resume_id
            }
        )
        
        logger.info(f"Insights generated for resume {resume_id}")
        
        return ResumeInsightsResponse(**insights)
        
    except Exception as e:
        logger.error(f"Error generating insights for resume {resume_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate insights: {str(e)}"
        )


@router.post("/{resume_id}/cover-letter", response_model=CoverLetterResponse)
async def generate_cover_letter(
    resume_id: int,
    request: CoverLetterRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> CoverLetterResponse:
    """Generate AI-powered cover letter for a specific job."""
    resume = db.get(Resume, resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Check ownership
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resume"
        )
    
    try:
        # Generate cover letter using AI service
        analyzer_service = ResumeAnalyzerService()
        cover_letter = await analyzer_service.generate_cover_letter(
            resume, 
            request.job_description,
            request.user_name or current_user.username
        )
        
        # Send notification
        background_tasks.add_task(
            push_notification,
            current_user.id,
            {
                "type": "cover_letter_generated",
                "title": "Cover Letter Ready",
                "message": "Your personalized cover letter has been generated!",
                "resume_id": resume_id
            }
        )
        
        logger.info(f"Cover letter generated for resume {resume_id}")
        
        return CoverLetterResponse(**cover_letter)
        
    except Exception as e:
        logger.error(f"Error generating cover letter for resume {resume_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate cover letter: {str(e)}"
        )


@router.post("/{resume_id}/job-matches", response_model=JobMatchingResponse)
async def get_job_matches(
    resume_id: int,
    request: JobMatchingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> JobMatchingResponse:
    """
    Find and rank job matches for a resume across multiple platforms.
    
    This endpoint fetches jobs from LinkedIn, Naukri, and Indeed,
    then uses AI to rank them based on resume compatibility.
    """
    # Validate resume exists and user owns it
    resume = db.get(Resume, resume_id)
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resume"
        )
    
    if not resume.metadata or not resume.metadata.get("full_text"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume must be parsed before job matching"
        )
    
    try:
        # Extract resume text for AI analysis
        resume_text = resume.metadata.get("full_text", "")
        
        # Prepare job search preferences
        preferences = {
            "role": request.preferences.get("role", "Software Developer"),
            "location": request.preferences.get("location", "India"),
            "experience": request.preferences.get("experience"),
            "salary_range": request.preferences.get("salary_range"),
            "job_type": request.preferences.get("job_type"),
            "remote": request.preferences.get("remote", False),
            "country": request.preferences.get("country", "in"),
            
            # Platform preferences
            "include_linkedin": request.preferences.get("include_linkedin", True),
            "include_naukri": request.preferences.get("include_naukri", True),
            "include_indeed": request.preferences.get("include_indeed", True),
        }
        
        logger.info(f"Starting job matching for resume {resume_id} with preferences: {preferences}")
        
        # Fetch and rank jobs using AI agent
        job_results = await fetch_and_rank_jobs(resume_text, preferences)
        
        # Send notification about job matching completion
        background_tasks.add_task(
            push_notification,
            current_user.id,
            {
                "type": "job_match",
                "title": "Job Matches Found",
                "message": f"Found {job_results['total_jobs']} job matches for your profile!",
                "resume_id": resume_id,
                "job_count": job_results['total_jobs']
            }
        )
        
        logger.info(
            f"Job matching completed for resume {resume_id}: "
            f"{job_results['total_jobs']} jobs in {job_results['processing_time']}s"
        )
        
        return JobMatchingResponse(
            resume_id=resume_id,
            total_jobs=job_results["total_jobs"],
            jobs=job_results["jobs"],
            insights=job_results["insights"],
            processing_time=job_results["processing_time"],
            status=job_results["status"],
            message=job_results["message"]
        )
        
    except Exception as e:
        logger.error(f"Error in job matching for resume {resume_id}: {e}")
        
        # Send error notification
        background_tasks.add_task(
            push_notification,
            current_user.id,
            {
                "type": "job_match_error",
                "title": "Job Matching Failed", 
                "message": "There was an error finding job matches. Please try again.",
                "resume_id": resume_id
            }
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to find job matches: {str(e)}"
        ) 