"""
Cover letter generation API endpoints
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from loguru import logger

from app.services.crewai_service import CrewAIService


router = APIRouter()


class CoverLetterRequest(BaseModel):
    """Request model for cover letter generation"""
    resume_text: str = Field(..., description="Resume text content")
    job_description: str = Field(..., description="Job description")
    company_name: str = Field(..., description="Company name")
    position_title: str = Field(..., description="Position title")


class CoverLetterResponse(BaseModel):
    """Response model for cover letter"""
    success: bool
    cover_letter: str = None
    error: str = None


def get_crewai_service(request: Request) -> CrewAIService:
    """Dependency to get CrewAI service"""
    return request.app.state.crewai_service


@router.post("/generate_cover_letter", response_model=CoverLetterResponse)
async def generate_cover_letter(
    request: CoverLetterRequest,
    crewai_service: CrewAIService = Depends(get_crewai_service)
):
    """
    Generate personalized cover letter
    """
    try:
        if not all([request.resume_text.strip(), request.job_description.strip(), 
                   request.company_name.strip(), request.position_title.strip()]):
            raise HTTPException(status_code=400, detail="All fields are required")
        
        # Use CrewAI service to generate cover letter
        result = await crewai_service.generate_cover_letter(
            resume_text=request.resume_text,
            job_description=request.job_description,
            company_name=request.company_name
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Cover letter generation failed"))
        
        logger.info(f"Successfully generated cover letter for {request.company_name}")
        
        return CoverLetterResponse(
            success=True,
            cover_letter=result["cover_letter"]
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cover letter generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cover letter generation failed: {str(e)}") 