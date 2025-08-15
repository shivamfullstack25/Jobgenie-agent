from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from loguru import logger

from app.agents.base_agent import create_base_llm


def fetch_jobs(preferences: dict) -> list[dict]:
    """
    Mock job scraper - returns sample jobs.
    TODO: Implement real scraping from LinkedIn/Indeed/Naukri in Phase 3.
    """
    sample_jobs = [
        {
            "title": "Senior Software Engineer",
            "company": "TechCorp Inc",
            "location": "San Francisco, CA",
            "description": "Join our team building scalable web applications using Python, FastAPI, and React. 5+ years experience required.",
            "requirements": ["Python", "FastAPI", "React", "AWS", "5+ years experience"],
            "salary_range": "$120k-160k",
            "remote": True,
            "job_type": "full-time",
            "posted_date": "2024-01-15"
        },
        {
            "title": "Data Scientist",
            "company": "DataFlow Analytics",
            "location": "New York, NY",
            "description": "Analyze large datasets and build ML models. Experience with Python, pandas, scikit-learn required.",
            "requirements": ["Python", "Machine Learning", "pandas", "SQL", "Statistics"],
            "salary_range": "$110k-140k",
            "remote": False,
            "job_type": "full-time",
            "posted_date": "2024-01-14"
        },
        {
            "title": "Full Stack Developer",
            "company": "StartupXYZ",
            "location": "Austin, TX",
            "description": "Build end-to-end web applications. Experience with Node.js, React, and MongoDB preferred.",
            "requirements": ["JavaScript", "Node.js", "React", "MongoDB", "3+ years experience"],
            "salary_range": "$90k-120k",
            "remote": True,
            "job_type": "full-time",
            "posted_date": "2024-01-13"
        },
        {
            "title": "DevOps Engineer",
            "company": "CloudTech Solutions",
            "location": "Seattle, WA",
            "description": "Manage cloud infrastructure and CI/CD pipelines. AWS, Docker, Kubernetes experience required.",
            "requirements": ["AWS", "Docker", "Kubernetes", "CI/CD", "Linux", "4+ years experience"],
            "salary_range": "$130k-170k",
            "remote": True,
            "job_type": "full-time",
            "posted_date": "2024-01-12"
        }
    ]
    
    # Filter by preferences (basic implementation)
    filtered_jobs = []
    for job in sample_jobs:
        if preferences.get("remote_only", False) and not job.get("remote", False):
            continue
        if preferences.get("location") and preferences["location"].lower() not in job["location"].lower():
            continue
        filtered_jobs.append(job)
    
    return filtered_jobs


async def match_jobs(resume_text: str, preferences: dict) -> list[dict]:
    """
    Fetch jobs and use LLM to rank them based on resume text + preferences.
    Returns jobs sorted by match score (highest first).
    """
    try:
        # Get jobs (mocked for now)
        scraped_jobs = fetch_jobs(preferences)
        
        if not scraped_jobs:
            return []
        
        prompt = PromptTemplate.from_template("""
You are an expert job matching specialist. Given a resume and a job description, 
calculate a match score from 0-100 based on:

1. Skills alignment (40%)
2. Experience level match (30%) 
3. Industry/domain fit (20%)
4. Location/remote preferences (10%)

Resume Summary:
{resume_text}

Job Details:
Title: {job_title}
Company: {company}
Description: {job_description}
Requirements: {requirements}
Location: {location}
Remote: {remote}

Provide only a single number (0-100) representing the match score.
""")
        
        llm = create_base_llm(temperature=0.1)  # Very low temperature for consistent scoring
        chain = LLMChain(prompt=prompt, llm=llm)
        
        # Score each job
        scored_jobs = []
        resume_summary = resume_text[:2000]  # Limit resume text length
        
        for job in scraped_jobs:
            try:
                score_result = await chain.arun({
                    "resume_text": resume_summary,
                    "job_title": job["title"],
                    "company": job["company"],
                    "job_description": job["description"],
                    "requirements": ", ".join(job["requirements"]),
                    "location": job["location"],
                    "remote": job["remote"]
                })
                
                # Extract numeric score
                score = 0
                try:
                    score = int(score_result.strip())
                    score = max(0, min(100, score))  # Ensure score is between 0-100
                except ValueError:
                    logger.warning(f"Could not parse score: {score_result}")
                    score = 50  # Default score
                
                job_with_score = {**job, "match_score": score}
                scored_jobs.append(job_with_score)
                
            except Exception as e:
                logger.error(f"Error scoring job {job['title']}: {str(e)}")
                # Add job with default score
                job_with_score = {**job, "match_score": 50}
                scored_jobs.append(job_with_score)
        
        # Sort by match score (highest first)
        ranked_jobs = sorted(scored_jobs, key=lambda x: x["match_score"], reverse=True)
        
        return ranked_jobs[:10]  # Return top 10 matches
        
    except Exception as e:
        logger.error(f"Error in job matching: {str(e)}")
        return fetch_jobs(preferences)  # Return unscored jobs as fallback 