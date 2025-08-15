"""
Insights generation API endpoints
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from loguru import logger

from app.services.crewai_service import CrewAIService


router = APIRouter()


class InsightsRequest(BaseModel):
    """Request model for insights generation"""
    user_profile: Dict[str, Any] = Field(..., description="User profile data")
    resume_text: Optional[str] = Field(default="", description="Resume text")
    job_preferences: Optional[Dict[str, Any]] = Field(default=None, description="Job preferences")


class InsightsResponse(BaseModel):
    """Response model for insights"""
    success: bool
    insights: Optional[str] = None
    recommendations: Optional[list] = None
    error: Optional[str] = None


def get_crewai_service(request: Request) -> CrewAIService:
    """Dependency to get CrewAI service"""
    return request.app.state.crewai_service


@router.post("/generate_insights", response_model=InsightsResponse)
async def generate_insights(
    request: InsightsRequest,
    crewai_service: CrewAIService = Depends(get_crewai_service)
):
    """
    Generate personalized career insights
    """
    try:
        # Use CrewAI career coach for insights
        result = await crewai_service.career_coaching(
            user_profile=request.user_profile,
            question="Provide comprehensive career insights and recommendations based on my profile"
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Insights generation failed"))
        
        logger.info("Successfully generated career insights")
        
        return InsightsResponse(
            success=True,
            insights=result["advice"],
            recommendations=_parse_recommendations(result["advice"])
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Insights generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Insights generation failed: {str(e)}")


def _parse_recommendations(insights_text: str) -> list:
    """Parse recommendations from insights text"""
    # Simple implementation - would be enhanced with better parsing
    recommendations = []
    lines = insights_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if line.startswith('•') or line.startswith('-') or line.startswith('*'):
            recommendations.append(line[1:].strip())
        elif any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'should', 'consider']):
            recommendations.append(line)
    
    return recommendations[:5]  # Return top 5 recommendations 