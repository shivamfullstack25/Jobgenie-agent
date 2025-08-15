"""
Auto-apply API endpoints
"""

from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from loguru import logger

from app.services.playwright_service import PlaywrightService


router = APIRouter()


class AutoApplyRequest(BaseModel):
    """Request model for auto-apply"""
    job_urls: List[str] = Field(..., description="List of job URLs to apply to")
    application_data: Dict[str, Any] = Field(..., description="Application data")
    resume_path: Optional[str] = Field(default=None, description="Path to resume file")


class AutoApplyResponse(BaseModel):
    """Response model for auto-apply"""
    success: bool
    results: List[Dict[str, Any]] = []
    summary: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


def get_playwright_service(request: Request) -> PlaywrightService:
    """Dependency to get Playwright service"""
    return request.app.state.playwright_service


@router.post("/auto_apply", response_model=AutoApplyResponse)
async def auto_apply(
    request: AutoApplyRequest,
    playwright_service: PlaywrightService = Depends(get_playwright_service)
):
    """
    Automatically apply to multiple job postings
    """
    try:
        if not request.job_urls:
            raise HTTPException(status_code=400, detail="At least one job URL is required")
        
        if not request.application_data:
            raise HTTPException(status_code=400, detail="Application data is required")
        
        results = []
        successful_applications = 0
        failed_applications = 0
        
        # Apply to each job
        for job_url in request.job_urls:
            try:
                result = await playwright_service.auto_apply_to_job(
                    job_url=job_url,
                    application_data=request.application_data
                )
                
                results.append(result)
                
                if result["success"]:
                    successful_applications += 1
                else:
                    failed_applications += 1
                    
            except Exception as e:
                logger.error(f"Auto-apply failed for {job_url}: {e}")
                results.append({
                    "success": False,
                    "url": job_url,
                    "error": str(e)
                })
                failed_applications += 1
        
        # Prepare summary
        summary = {
            "total_jobs": len(request.job_urls),
            "successful_applications": successful_applications,
            "failed_applications": failed_applications,
            "success_rate": (successful_applications / len(request.job_urls)) * 100
        }
        
        logger.info(f"Auto-apply completed: {successful_applications}/{len(request.job_urls)} successful")
        
        return AutoApplyResponse(
            success=True,
            results=results,
            summary=summary
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auto-apply process failed: {e}")
        raise HTTPException(status_code=500, detail=f"Auto-apply process failed: {str(e)}") 