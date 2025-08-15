"""
Resume Insights API - Refactored to use Agent Microservice
=========================================================

This module provides AI-powered resume insights by calling the Agent Microservice
instead of direct AI library integrations.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlmodel import Session, select
from pydantic import BaseModel, Field

from app.core.database import get_session
from app.core.dependencies import get_current_active_user
from app.core.logging import get_logger
from app.models.user import User
from app.models.user_resume import UserResume
from app.services.agent_client import get_agent_client, AgentClientError
from app.services.activity_logger import log_activity
from app.models.activity_log import ActivityType
from app.utils.retry import retry_async

logger = get_logger("jobgenie.api.resume_insights")
router = APIRouter(prefix="/resume/insights", tags=["Resume Insights"])


class ResumeInsightsRequest(BaseModel):
    """Request model for resume insights."""
    resume_id: Optional[int] = Field(None, description="Specific resume ID, or use current active resume")
    job_description: Optional[str] = Field(None, description="Target job description for analysis")
    include_suggestions: bool = Field(True, description="Include improvement suggestions")


class ResumeInsightsResponse(BaseModel):
    """Response model for resume insights."""
    success: bool
    analysis: str
    score: Optional[int] = Field(None, description="Resume score out of 100")
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    ats_score: Optional[int] = Field(None, description="ATS optimization score")
    processing_time: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class CoverLetterRequest(BaseModel):
    """Request model for cover letter generation."""
    resume_id: Optional[int] = Field(None, description="Resume to use")
    job_description: str = Field(..., min_length=50, description="Job description")
    company_name: str = Field(..., min_length=1, description="Company name")
    position_title: str = Field(..., min_length=1, description="Position title")


class CoverLetterResponse(BaseModel):
    """Response model for cover letter generation."""
    success: bool
    cover_letter: str
    processing_time: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


@router.post("/analyze", response_model=ResumeInsightsResponse)
async def analyze_resume(
    request: ResumeInsightsRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> ResumeInsightsResponse:
    """
    Analyze resume using AI Agent Microservice and provide detailed insights.
    """
    start_time = datetime.utcnow()
    
    try:
        # Get resume content
        resume_content = await _get_resume_content(
            user_id=current_user.id,
            resume_id=request.resume_id,
            db=db
        )
        
        if not resume_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No resume found for analysis"
            )
        
        # Call Agent Microservice for analysis
        agent_client = await get_agent_client()
        
        analysis_result = await retry_async(
            agent_client.analyze_resume,
            kwargs={
                "resume_text": resume_content,
                "job_description": request.job_description or ""
            },
            max_attempts=3,
            delay=1.0
        )
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Parse analysis result
        insights_response = ResumeInsightsResponse(
            success=analysis_result.get("success", False),
            analysis=analysis_result.get("analysis", "Analysis unavailable"),
            score=analysis_result.get("score"),
            strengths=_extract_list_from_analysis(analysis_result.get("analysis", ""), "strengths"),
            improvements=_extract_list_from_analysis(analysis_result.get("analysis", ""), "improvements"),
            keywords=_extract_list_from_analysis(analysis_result.get("analysis", ""), "keywords"),
            ats_score=_calculate_ats_score(analysis_result.get("analysis", "")),
            processing_time=processing_time
        )
        
        # Log activity in background
        background_tasks.add_task(
            _log_insights_activity,
            user_id=current_user.id,
            analysis_score=insights_response.score,
            processing_time=processing_time,
            db=db
        )
        
        logger.info(f"Resume insights generated for user {current_user.id} in {processing_time:.2f}s")
        return insights_response
        
    except AgentClientError as e:
        logger.error(f"Agent service error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI analysis service is currently unavailable: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Resume insights error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while analyzing your resume"
        )


@router.post("/cover-letter", response_model=CoverLetterResponse)
async def generate_cover_letter(
    request: CoverLetterRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
) -> CoverLetterResponse:
    """
    Generate personalized cover letter using AI Agent Microservice.
    """
    start_time = datetime.utcnow()
    
    try:
        # Get resume content
        resume_content = await _get_resume_content(
            user_id=current_user.id,
            resume_id=request.resume_id,
            db=db
        )
        
        if not resume_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No resume found for cover letter generation"
            )
        
        # Call Agent Microservice for cover letter generation
        agent_client = await get_agent_client()
        
        cover_letter_result = await retry_async(
            agent_client.generate_cover_letter,
            kwargs={
                "resume_text": resume_content,
                "job_description": request.job_description,
                "company_name": request.company_name,
                "position_title": request.position_title
            },
            max_attempts=3,
            delay=1.0
        )
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Create response
        response = CoverLetterResponse(
            success=cover_letter_result.get("success", False),
            cover_letter=cover_letter_result.get("cover_letter", "Cover letter generation failed"),
            processing_time=processing_time
        )
        
        # Log activity in background
        background_tasks.add_task(
            _log_cover_letter_activity,
            user_id=current_user.id,
            company_name=request.company_name,
            position_title=request.position_title,
            processing_time=processing_time,
            db=db
        )
        
        logger.info(f"Cover letter generated for user {current_user.id} at {request.company_name}")
        return response
        
    except AgentClientError as e:
        logger.error(f"Agent service error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI cover letter service is currently unavailable: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Cover letter generation error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating your cover letter"
        )


# ===================================================================
# Helper Functions
# ===================================================================

async def _get_resume_content(user_id: int, resume_id: Optional[int], db: Session) -> Optional[str]:
    """Get resume content for the user."""
    try:
        if resume_id:
            # Get specific resume by ID
            resume_stmt = select(UserResume).where(
                UserResume.id == resume_id,
                UserResume.user_id == user_id
            )
        else:
            # Get current active resume
            resume_stmt = select(UserResume).where(
                UserResume.user_id == user_id,
                UserResume.is_active == True
            ).order_by(UserResume.updated_at.desc())
        
        resume = db.exec(resume_stmt).first()
        return resume.content if resume else None
        
    except Exception as e:
        logger.error(f"Failed to get resume content for user {user_id}: {e}")
        return None


def _extract_list_from_analysis(analysis_text: str, section_type: str) -> list[str]:
    """Extract lists from analysis text (basic implementation)."""
    # This is a simplified parser - in production you'd want more sophisticated parsing
    lines = analysis_text.split('\n')
    items = []
    
    in_section = False
    section_keywords = {
        "strengths": ["strength", "strong", "good", "excellent"],
        "improvements": ["improve", "weakness", "enhance", "better"],
        "keywords": ["keyword", "skill", "technology", "tool"]
    }
    
    for line in lines:
        line = line.strip()
        if any(keyword in line.lower() for keyword in section_keywords.get(section_type, [])):
            in_section = True
            continue
        
        if in_section and (line.startswith('•') or line.startswith('-') or line.startswith('*')):
            items.append(line[1:].strip())
        elif in_section and line == '':
            break
    
    return items[:5]  # Return top 5 items


def _calculate_ats_score(analysis_text: str) -> Optional[int]:
    """Calculate ATS score from analysis (basic implementation)."""
    # Simple keyword-based scoring
    ats_keywords = ["ats", "applicant tracking", "keyword", "format", "parsing"]
    
    if any(keyword in analysis_text.lower() for keyword in ats_keywords):
        # Extract score if mentioned in analysis
        import re
        score_match = re.search(r'ats.*?(\d{1,3})', analysis_text.lower())
        if score_match:
            return min(int(score_match.group(1)), 100)
    
    return None


async def _log_insights_activity(
    user_id: int,
    analysis_score: Optional[int],
    processing_time: float,
    db: Session
) -> None:
    """Log resume insights activity."""
    try:
        await log_activity(
            user_id=user_id,
            activity_type=ActivityType.RESUME_ANALYSIS,
            description="Generated AI resume insights",
            metadata={
                "analysis_score": analysis_score,
                "processing_time": processing_time,
                "agent_service": "microservice"
            },
            db=db
        )
    except Exception as e:
        logger.error(f"Failed to log insights activity for user {user_id}: {e}")


async def _log_cover_letter_activity(
    user_id: int,
    company_name: str,
    position_title: str,
    processing_time: float,
    db: Session
) -> None:
    """Log cover letter generation activity."""
    try:
        await log_activity(
            user_id=user_id,
            activity_type=ActivityType.COVER_LETTER_GENERATION,
            description=f"Generated cover letter for {position_title} at {company_name}",
            metadata={
                "company_name": company_name,
                "position_title": position_title,
                "processing_time": processing_time,
                "agent_service": "microservice"
            },
            db=db
        )
    except Exception as e:
        logger.error(f"Failed to log cover letter activity for user {user_id}: {e}") 