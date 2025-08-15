import asyncio
from loguru import logger

from app.agents.cover_letter_agent import generate_cover_letter
from app.agents.job_matching_agent import match_jobs
from app.agents.resume_insights_agent import generate_resume_insights


async def run_full_jobgenie_flow(resume_text: str, job_description: str, preferences: dict) -> dict:
    """
    Orchestrates all agents in sequence:
    1. Resume insights
    2. Job matching
    3. Cover letter generation
    
    Returns comprehensive analysis and recommendations.
    """
    try:
        # Run insights and job matching in parallel (they don't depend on each other)
        insights_task = generate_resume_insights(resume_text)
        jobs_task = match_jobs(resume_text, preferences)
        
        # Wait for both to complete
        insights, jobs = await asyncio.gather(insights_task, jobs_task)
        
        # Generate cover letter for the specific job description
        cover_letter = await generate_cover_letter(resume_text, job_description)
        
        return {
            "insights": insights,
            "job_matches": jobs,
            "cover_letter": cover_letter,
            "status": "success"
        }
        
    except Exception as e:
        logger.error(f"Error in full JobGenie flow: {str(e)}")
        return {
            "insights": {"error": "Analysis failed"},
            "job_matches": [],
            "cover_letter": "Cover letter generation failed",
            "status": "error",
            "error_message": str(e)
        }


async def run_insights_only(resume_text: str) -> dict:
    """
    Run only resume insights analysis.
    """
    try:
        insights = await generate_resume_insights(resume_text)
        return {
            "insights": insights,
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error generating insights: {str(e)}")
        return {
            "insights": {"error": "Analysis failed"},
            "status": "error",
            "error_message": str(e)
        }


async def run_job_matching_only(resume_text: str, preferences: dict) -> dict:
    """
    Run only job matching analysis.
    """
    try:
        jobs = await match_jobs(resume_text, preferences)
        return {
            "job_matches": jobs,
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error in job matching: {str(e)}")
        return {
            "job_matches": [],
            "status": "error",
            "error_message": str(e)
        }


async def run_cover_letter_only(resume_text: str, job_description: str, user_name: str = None) -> dict:
    """
    Generate only cover letter.
    """
    try:
        cover_letter = await generate_cover_letter(resume_text, job_description, user_name)
        return {
            "cover_letter": cover_letter,
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error generating cover letter: {str(e)}")
        return {
            "cover_letter": "Cover letter generation failed",
            "status": "error",
            "error_message": str(e)
        } 