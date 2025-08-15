"""
Job Fetching and Ranking Agent
Uses OpenAI and CrewAI to intelligently find and rank job opportunities
"""

from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from crewai import Agent, Task, Crew
from loguru import logger

from app.core.config import settings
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
            "title": "ML Engineer",
            "company": "AI Solutions Ltd",
            "location": "Seattle, WA",
            "description": "Design and deploy machine learning models at scale. Experience with TensorFlow, PyTorch, and cloud platforms required.",
            "requirements": ["Python", "TensorFlow", "PyTorch", "AWS", "MLOps", "4+ years experience"],
            "salary_range": "$130k-170k",
            "remote": True,
            "job_type": "full-time",
            "posted_date": "2024-01-12"
        }
    ]
    
    logger.info(f"Fetched {len(sample_jobs)} sample jobs for preferences: {preferences}")
    return sample_jobs


class JobFetchingAgent:
    """AI-powered job fetching and ranking system."""
    
    def __init__(self):
        # Use environment-based LLM configuration
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=settings.openai_temperature,
            api_key=settings.openai_api_key,
            max_tokens=settings.openai_max_tokens,
        )
        
        # Job platform configuration from environment
        self.platforms = settings.job_search_sites if hasattr(settings, 'job_search_sites') else ["linkedin", "indeed", "glassdoor"]
        self.max_jobs_per_platform = 15
        
    def _create_job_ranking_agent(self) -> Agent:
        """Create CrewAI agent for job ranking."""
        return Agent(
            role="Job Compatibility Analyst",
            goal="Analyze job postings and rank them based on resume compatibility",
            backstory="""You are an expert career consultant and recruiter with deep understanding 
                        of job requirements and candidate profiles. You excel at matching candidates 
                        to suitable job opportunities by analyzing skills, experience, and job requirements.""",
            verbose=settings.debug if hasattr(settings, 'debug') else False,
            allow_delegation=False,
            llm=self.llm
        )

    def _create_ranking_task(self, resume_data: Dict[str, Any], jobs: List[Dict[str, Any]]) -> Task:
        """Create task for ranking jobs."""
        return Task(
            description=f"""
            Given this resume data: {resume_data}
            And these job postings: {jobs}
            
            Rank the jobs from most to least compatible based on:
            1. Skills match (technical and soft skills)
            2. Experience level alignment
            3. Education requirements
            4. Industry relevance
            5. Growth potential
            
            Return a ranked list with compatibility scores (0-100) and detailed reasoning.
            """,
            agent=self._create_job_ranking_agent(),
            expected_output="A ranked list of jobs with compatibility scores and reasoning"
        )

    async def fetch_and_rank_jobs(
        self, 
        user_preferences: Dict[str, Any], 
        resume_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Fetch jobs from multiple platforms and rank them using AI.
        
        Args:
            user_preferences: User job search preferences
            resume_data: Parsed resume data for matching
            
        Returns:
            List of ranked job opportunities with compatibility scores
        """
        try:
            # Fetch jobs from platforms (currently mock data)
            all_jobs = fetch_jobs(user_preferences)
            
            if not all_jobs:
                logger.warning("No jobs found for given preferences")
                return []
            
            # Create CrewAI agents and tasks for ranking
            ranking_agent = self._create_job_ranking_agent()
            ranking_task = self._create_ranking_task(resume_data, all_jobs)
            
            # Execute ranking crew
            crew = Crew(
                agents=[ranking_agent],
                tasks=[ranking_task],
                verbose=settings.debug if hasattr(settings, 'debug') else False
            )
            
            # Get AI ranking results
            ranking_result = crew.kickoff()
            
            # Process and format results
            ranked_jobs = self._process_ranking_results(all_jobs, ranking_result)
            
            logger.info(f"Successfully ranked {len(ranked_jobs)} jobs")
            return ranked_jobs
            
        except Exception as e:
            logger.error(f"Error in job fetching and ranking: {str(e)}")
            # Return original jobs with basic scoring as fallback
            return self._fallback_ranking(all_jobs, resume_data)

    def _process_ranking_results(
        self, 
        jobs: List[Dict[str, Any]], 
        ranking_result: str
    ) -> List[Dict[str, Any]]:
        """Process AI ranking results and combine with job data."""
        try:
            # For now, return jobs with mock compatibility scores
            # TODO: Parse actual AI ranking results
            for i, job in enumerate(jobs):
                job['compatibility_score'] = max(95 - (i * 10), 60)
                job['ranking_reason'] = f"Strong match for skills and experience level"
                job['ai_generated'] = True
            
            return sorted(jobs, key=lambda x: x['compatibility_score'], reverse=True)
            
        except Exception as e:
            logger.error(f"Error processing ranking results: {str(e)}")
            return self._fallback_ranking(jobs, {})

    def _fallback_ranking(
        self, 
        jobs: List[Dict[str, Any]], 
        resume_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fallback ranking method without AI."""
        for i, job in enumerate(jobs):
            job['compatibility_score'] = max(80 - (i * 5), 50)
            job['ranking_reason'] = "Basic compatibility assessment"
            job['ai_generated'] = False
        
        return jobs


# Module-level convenience function
async def fetch_and_rank_jobs(
    user_preferences: Dict[str, Any], 
    resume_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Convenience function to fetch and rank jobs using JobFetchingAgent.
    
    Args:
        user_preferences: User's job search preferences
        resume_data: Parsed resume data
        
    Returns:
        List of ranked job opportunities
    """
    agent = JobFetchingAgent()
    return await agent.fetch_and_rank_jobs(user_preferences, resume_data) 