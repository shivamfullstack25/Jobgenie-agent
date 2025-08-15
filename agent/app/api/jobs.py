"""
Job search API endpoints
"""

from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from loguru import logger

from app.services.crewai_service import CrewAIService
from app.services.playwright_service import PlaywrightService


router = APIRouter()


class JobSearchRequest(BaseModel):
    """Request model for job search"""
    keywords: str = Field(..., description="Job search keywords")
    location: str = Field(default="", description="Job location")
    job_type: str = Field(default="full-time", description="Job type")
    experience_level: str = Field(default="", description="Experience level")
    max_results: int = Field(default=10, description="Maximum number of results")


class JobSearchResponse(BaseModel):
    """Response model for job search"""
    success: bool
    jobs: List[Dict[str, Any]] = []
    recommendations: Optional[str] = None
    error: Optional[str] = None


def get_crewai_service(request: Request) -> CrewAIService:
    """Dependency to get CrewAI service"""
    return request.app.state.crewai_service


def get_playwright_service(request: Request) -> PlaywrightService:
    """Dependency to get Playwright service"""
    return request.app.state.playwright_service


@router.post("/search_jobs", response_model=JobSearchResponse)
async def search_jobs(
    request: JobSearchRequest,
    crewai_service: CrewAIService = Depends(get_crewai_service),
    playwright_service: PlaywrightService = Depends(get_playwright_service)
):
    """
    Search for job opportunities and provide recommendations
    """
    try:
        if not request.keywords.strip():
            raise HTTPException(status_code=400, detail="Keywords are required")
        
        # Build search criteria
        search_criteria = {
            "keywords": request.keywords,
            "location": request.location,
            "job_type": request.job_type,
            "experience_level": request.experience_level
        }
        
        # Get AI recommendations for job search strategy
        recommendations_result = await crewai_service.search_jobs(search_criteria)
        
        # For demo purposes, return mock job data
        # In production, this would integrate with real job boards
        mock_jobs = _generate_mock_jobs(request)
        
        logger.info(f"Job search completed: {len(mock_jobs)} jobs found")
        
        return JobSearchResponse(
            success=True,
            jobs=mock_jobs,
            recommendations=recommendations_result.get("recommendations") if recommendations_result["success"] else None
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Job search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Job search failed: {str(e)}")


def _generate_mock_jobs(request: JobSearchRequest) -> List[Dict[str, Any]]:
    """Generate mock job data for demo purposes"""
    mock_jobs = [
        {
            "id": "job_1",
            "title": f"Senior {request.keywords}",
            "company": "TechCorp Inc",
            "location": request.location or "Remote",
            "salary": "$90,000 - $120,000",
            "description": f"We are looking for an experienced {request.keywords} professional...",
            "url": "https://example.com/job/1",
            "posted_date": "2024-01-15",
            "job_type": request.job_type
        },
        {
            "id": "job_2", 
            "title": f"{request.keywords} Specialist",
            "company": "InnovateNow LLC",
            "location": request.location or "New York, NY",
            "salary": "$75,000 - $95,000",
            "description": f"Join our team as a {request.keywords} specialist...",
            "url": "https://example.com/job/2",
            "posted_date": "2024-01-14",
            "job_type": request.job_type
        }
    ]
    
    return mock_jobs[:request.max_results] 