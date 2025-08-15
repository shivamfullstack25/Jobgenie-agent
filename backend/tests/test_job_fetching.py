"""
Tests for job fetching and ranking functionality.

This module tests the job scraping agents, caching system, and AI-powered
job ranking across multiple platforms.
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch
from typing import List, Dict, Any

from app.agents.job_fetching_agent import (
    JobFetchingAgent,
    fetch_and_rank_jobs,
    test_job_fetching
)
from app.services.scraping.linkedin_scraper import fetch_linkedin_jobs
from app.services.scraping.naukri_scraper import fetch_naukri_jobs
from app.services.scraping.indeed_scraper import fetch_indeed_jobs
from app.services.scraping.cache import (
    get_cached_jobs,
    set_cached_jobs,
    generate_cache_key,
    clear_job_cache
)


class TestJobFetchingAgent:
    """Test the JobFetchingAgent class."""
    
    @pytest.fixture
    def agent(self):
        """Create a JobFetchingAgent instance for testing."""
        return JobFetchingAgent()
    
    @pytest.fixture
    def sample_jobs(self):
        """Sample job data for testing."""
        return [
            {
                "title": "Senior Python Developer",
                "company": "TechCorp",
                "location": "Bangalore",
                "link": "https://linkedin.com/jobs/123",
                "platform": "linkedin",
                "description": "Python, Django, React, 5+ years experience",
                "salary": "15-25 LPA",
                "remote": False,
                "scraped_at": 1642597200.0
            },
            {
                "title": "Full Stack Developer", 
                "company": "StartupXYZ",
                "location": "Mumbai",
                "link": "https://naukri.com/jobs/456",
                "platform": "naukri",
                "description": "JavaScript, Node.js, React, 3+ years",
                "salary": "8-15 LPA",
                "remote": True,
                "scraped_at": 1642597200.0
            },
            {
                "title": "Backend Engineer",
                "company": "BigTech Inc",
                "location": "Hyderabad", 
                "link": "https://indeed.com/jobs/789",
                "platform": "indeed",
                "description": "Python, FastAPI, microservices",
                "salary": "20-30 LPA",
                "remote": False,
                "scraped_at": 1642597200.0
            }
        ]
    
    @pytest.fixture
    def sample_resume_text(self):
        """Sample resume text for testing."""
        return """
        John Doe
        Software Engineer
        
        Experience:
        - 4 years of Python development
        - Django and FastAPI frameworks
        - React frontend development
        - AWS cloud services
        - Docker containerization
        
        Skills: Python, Django, React, AWS, Docker, PostgreSQL
        Education: B.Tech Computer Science
        """
    
    def test_agent_initialization(self, agent):
        """Test JobFetchingAgent initialization."""
        assert agent.platforms == ["linkedin", "naukri", "indeed"]
        assert agent.max_jobs_per_platform == 15
        assert agent.llm is not None
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_from_platform_linkedin(self, agent):
        """Test fetching jobs from LinkedIn platform."""
        with patch('app.agents.job_fetching_agent.fetch_linkedin_jobs') as mock_fetch:
            mock_fetch.return_value = [{"title": "Test Job", "platform": "linkedin"}]
            
            jobs = await agent.fetch_jobs_from_platform(
                "linkedin", "Python Developer", "Bangalore"
            )
            
            assert len(jobs) == 1
            assert jobs[0]["platform"] == "linkedin"
            mock_fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_from_platform_naukri(self, agent):
        """Test fetching jobs from Naukri platform."""
        with patch('app.agents.job_fetching_agent.fetch_naukri_jobs') as mock_fetch:
            mock_fetch.return_value = [{"title": "Test Job", "platform": "naukri"}]
            
            jobs = await agent.fetch_jobs_from_platform(
                "naukri", "Java Developer", "Delhi"
            )
            
            assert len(jobs) == 1
            assert jobs[0]["platform"] == "naukri"
            mock_fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_from_platform_indeed(self, agent):
        """Test fetching jobs from Indeed platform."""
        with patch('app.agents.job_fetching_agent.fetch_indeed_jobs') as mock_fetch:
            mock_fetch.return_value = [{"title": "Test Job", "platform": "indeed"}]
            
            jobs = await agent.fetch_jobs_from_platform(
                "indeed", "React Developer", "Chennai"
            )
            
            assert len(jobs) == 1
            assert jobs[0]["platform"] == "indeed"
            mock_fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_from_unknown_platform(self, agent):
        """Test fetching jobs from unknown platform returns empty list."""
        jobs = await agent.fetch_jobs_from_platform(
            "unknown", "Developer", "Location"
        )
        
        assert jobs == []
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_parallel_with_cache(self, agent, sample_jobs):
        """Test parallel job fetching with cache hit."""
        preferences = {
            "role": "Python Developer",
            "location": "Bangalore"
        }
        
        with patch('app.agents.job_fetching_agent.get_cached_jobs') as mock_cache:
            mock_cache.return_value = sample_jobs
            
            jobs = await agent.fetch_jobs_parallel(preferences)
            
            assert jobs == sample_jobs
            mock_cache.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_jobs_parallel_cache_miss(self, agent, sample_jobs):
        """Test parallel job fetching with cache miss."""
        preferences = {
            "role": "Python Developer",
            "location": "Bangalore",
            "include_linkedin": True,
            "include_naukri": False,
            "include_indeed": False
        }
        
        with patch('app.agents.job_fetching_agent.get_cached_jobs') as mock_cache, \
             patch('app.agents.job_fetching_agent.set_cached_jobs') as mock_set_cache, \
             patch.object(agent, 'fetch_jobs_from_platform') as mock_fetch:
            
            mock_cache.return_value = None
            mock_fetch.return_value = sample_jobs[:1]  # Only LinkedIn job
            
            jobs = await agent.fetch_jobs_parallel(preferences)
            
            assert len(jobs) == 1
            assert jobs[0]["platform"] == "linkedin"
            mock_set_cache.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_rank_jobs_with_ai(self, agent, sample_jobs, sample_resume_text):
        """Test AI-powered job ranking."""
        # Mock the CrewAI components
        mock_result = """
        [
            {"job_index": 0, "score": 8.5, "reasoning": "Strong Python skills match"},
            {"job_index": 1, "score": 6.0, "reasoning": "Good frontend skills"},
            {"job_index": 2, "score": 9.0, "reasoning": "Perfect backend match"}
        ]
        """
        
        with patch('crewai.Crew') as mock_crew_class:
            mock_crew = Mock()
            mock_crew.kickoff.return_value = mock_result
            mock_crew_class.return_value = mock_crew
            
            ranked_jobs = await agent.rank_jobs_with_ai(sample_resume_text, sample_jobs)
            
            assert len(ranked_jobs) == 3
            assert ranked_jobs[0]["fit_score"] == 9.0  # Highest score first
            assert ranked_jobs[0]["title"] == "Backend Engineer"
            assert ranked_jobs[1]["fit_score"] == 8.5
            assert ranked_jobs[2]["fit_score"] == 6.0
    
    @pytest.mark.asyncio
    async def test_rank_jobs_with_ai_error_fallback(self, agent, sample_jobs, sample_resume_text):
        """Test AI ranking fallback when AI fails."""
        with patch('crewai.Crew') as mock_crew_class:
            mock_crew_class.side_effect = Exception("AI service unavailable")
            
            ranked_jobs = await agent.rank_jobs_with_ai(sample_resume_text, sample_jobs)
            
            assert len(ranked_jobs) == 3
            # All jobs should have fallback scores
            for job in ranked_jobs:
                assert job["fit_score"] == 5.0
                assert job["fit_reasoning"] == "AI ranking unavailable"
    
    @pytest.mark.asyncio
    async def test_get_job_insights(self, agent, sample_jobs):
        """Test job insights generation."""
        # Add fit scores to jobs
        scored_jobs = sample_jobs.copy()
        scored_jobs[0]["fit_score"] = 8.5
        scored_jobs[1]["fit_score"] = 6.0
        scored_jobs[2]["fit_score"] = 9.0
        
        insights = await agent.get_job_insights(scored_jobs)
        
        assert insights["total_jobs"] == 3
        assert insights["platform_distribution"]["linkedin"] == 1
        assert insights["platform_distribution"]["naukri"] == 1
        assert insights["platform_distribution"]["indeed"] == 1
        assert insights["remote_percentage"] == 33.3  # 1 out of 3 remote
        assert insights["average_fit_score"] == 7.8  # (8.5 + 6.0 + 9.0) / 3
        assert insights["high_fit_jobs"] == 2  # Jobs with score >= 8.0


class TestJobScrapers:
    """Test individual job scrapers."""
    
    @pytest.mark.asyncio
    async def test_linkedin_scraper_basic_functionality(self):
        """Test LinkedIn scraper with mocked browser."""
        with patch('app.services.scraping.linkedin_scraper.async_playwright') as mock_playwright:
            # Mock playwright context
            mock_page = AsyncMock()
            mock_page.goto = AsyncMock()
            mock_page.content.return_value = """
            <div class="base-card job-card">
                <h3 class="base-search-card__title">Python Developer</h3>
                <h4 class="base-search-card__subtitle">TechCorp</h4>
                <span class="job-search-card__location">Bangalore</span>
                <a class="base-card__full-link" href="/jobs/123"></a>
            </div>
            """
            
            mock_context = AsyncMock()
            mock_context.new_page.return_value = mock_page
            
            mock_browser = AsyncMock()
            mock_browser.new_context.return_value = mock_context
            
            mock_p = AsyncMock()
            mock_p.chromium.launch.return_value = mock_browser
            
            mock_playwright.return_value.__aenter__.return_value = mock_p
            
            jobs = await fetch_linkedin_jobs("Python Developer", "Bangalore", max_jobs=5)
            
            # Should return empty list due to simplified mock
            # In real tests, we'd mock BeautifulSoup parsing too
            assert isinstance(jobs, list)
    
    @pytest.mark.asyncio
    async def test_scraper_error_handling(self):
        """Test scrapers handle errors gracefully."""
        with patch('app.services.scraping.linkedin_scraper.async_playwright') as mock_playwright:
            mock_playwright.side_effect = Exception("Browser failed to start")
            
            jobs = await fetch_linkedin_jobs("Python Developer", "Bangalore")
            
            # Should return empty list on error
            assert jobs == []


class TestJobCaching:
    """Test job caching functionality."""
    
    def test_generate_cache_key(self):
        """Test cache key generation."""
        key = generate_cache_key("linkedin", "Python Developer", "Bangalore")
        assert key == "jobs:linkedin:python_developer:bangalore"
        
        key_with_params = generate_cache_key(
            "naukri", "Java Developer", "Delhi", 
            {"experience": "3-5", "salary": "10-15"}
        )
        assert "experience:3-5" in key_with_params
        assert "salary:10-15" in key_with_params
    
    @pytest.mark.asyncio
    async def test_cache_operations(self):
        """Test cache set and get operations."""
        # Use mock Redis client for testing
        with patch('app.services.scraping.cache.get_redis_client') as mock_redis:
            mock_client = AsyncMock()
            mock_redis.return_value = mock_client
            
            # Test cache miss
            mock_client.get.return_value = None
            result = await get_cached_jobs("test_key")
            assert result is None
            
            # Test cache set
            mock_client.set.return_value = True
            test_jobs = [{"title": "Test Job"}]
            success = await set_cached_jobs("test_key", test_jobs, ttl=300)
            assert success is True
            
            # Test cache hit
            mock_client.get.return_value = '[{"title": "Test Job"}]'
            result = await get_cached_jobs("test_key")
            assert result == test_jobs
    
    @pytest.mark.asyncio
    async def test_cache_clear(self):
        """Test cache clearing functionality."""
        with patch('app.services.scraping.cache.get_redis_client') as mock_redis:
            mock_client = AsyncMock()
            mock_client.delete.return_value = 5
            mock_redis.return_value = mock_client
            
            deleted_count = await clear_job_cache("jobs:*")
            assert deleted_count == 5


class TestJobFetchingIntegration:
    """Integration tests for the complete job fetching workflow."""
    
    @pytest.mark.asyncio
    async def test_fetch_and_rank_jobs_success(self):
        """Test the main fetch_and_rank_jobs function."""
        resume_text = "Python developer with Django experience"
        preferences = {
            "role": "Python Developer",
            "location": "Bangalore",
            "include_linkedin": True,
            "include_naukri": False,
            "include_indeed": False
        }
        
        sample_jobs = [
            {
                "title": "Python Developer",
                "company": "TechCorp",
                "location": "Bangalore",
                "platform": "linkedin",
                "fit_score": 8.5
            }
        ]
        
        with patch('app.agents.job_fetching_agent.JobFetchingAgent') as mock_agent_class:
            mock_agent = Mock()
            mock_agent.fetch_jobs_parallel = AsyncMock(return_value=sample_jobs)
            mock_agent.rank_jobs_with_ai = AsyncMock(return_value=sample_jobs)
            mock_agent.get_job_insights = AsyncMock(return_value={"total_jobs": 1})
            mock_agent_class.return_value = mock_agent
            
            result = await fetch_and_rank_jobs(resume_text, preferences)
            
            assert result["status"] == "success"
            assert result["total_jobs"] == 1
            assert len(result["jobs"]) == 1
            assert "processing_time" in result
    
    @pytest.mark.asyncio
    async def test_fetch_and_rank_jobs_no_jobs_found(self):
        """Test behavior when no jobs are found."""
        resume_text = "Rare skill developer"
        preferences = {"role": "Rare Skill Developer", "location": "Unknown"}
        
        with patch('app.agents.job_fetching_agent.JobFetchingAgent') as mock_agent_class:
            mock_agent = Mock()
            mock_agent.fetch_jobs_parallel = AsyncMock(return_value=[])
            mock_agent_class.return_value = mock_agent
            
            result = await fetch_and_rank_jobs(resume_text, preferences)
            
            assert result["status"] == "success"
            assert result["total_jobs"] == 0
            assert result["jobs"] == []
            assert "No jobs found" in result["message"]
    
    @pytest.mark.asyncio
    async def test_fetch_and_rank_jobs_error(self):
        """Test error handling in fetch_and_rank_jobs."""
        resume_text = "Test resume"
        preferences = {"role": "Developer", "location": "Test"}
        
        with patch('app.agents.job_fetching_agent.JobFetchingAgent') as mock_agent_class:
            mock_agent_class.side_effect = Exception("Service unavailable")
            
            result = await fetch_and_rank_jobs(resume_text, preferences)
            
            assert result["status"] == "error"
            assert result["total_jobs"] == 0
            assert "Failed to fetch jobs" in result["message"]


class TestJobFetchingPerformance:
    """Performance tests for job fetching."""
    
    @pytest.mark.asyncio
    async def test_concurrent_platform_fetching(self):
        """Test that platforms are fetched concurrently, not sequentially."""
        agent = JobFetchingAgent()
        preferences = {
            "role": "Developer",
            "location": "Test",
            "include_linkedin": True,
            "include_naukri": True,
            "include_indeed": True
        }
        
        # Mock slow platform responses
        async def slow_fetch(*args, **kwargs):
            await asyncio.sleep(0.1)  # 100ms delay
            return [{"title": "Test Job", "platform": "test"}]
        
        with patch('app.agents.job_fetching_agent.get_cached_jobs', return_value=None), \
             patch('app.agents.job_fetching_agent.set_cached_jobs'), \
             patch.object(agent, 'fetch_jobs_from_platform', side_effect=slow_fetch):
            
            import time
            start_time = time.time()
            
            jobs = await agent.fetch_jobs_parallel(preferences)
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Should take ~100ms (concurrent) not ~300ms (sequential)
            assert duration < 0.2  # Allow some overhead
            assert len(jobs) == 3  # One from each platform


# Test fixtures for running specific tests
@pytest.mark.asyncio
async def test_job_fetching_basic():
    """Basic test of job fetching functionality."""
    result = await test_job_fetching()
    assert result["status"] in ["success", "error"]
    assert "total_jobs" in result
    assert "processing_time" in result


# Utility functions for manual testing
def run_linkedin_test():
    """Run LinkedIn scraper test manually."""
    async def test():
        jobs = await fetch_linkedin_jobs("Python Developer", "Bangalore", max_jobs=3)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"- {job.get('title')} at {job.get('company')}")
    
    asyncio.run(test())


def run_naukri_test():
    """Run Naukri scraper test manually."""
    async def test():
        jobs = await fetch_naukri_jobs("Java Developer", "Mumbai", max_jobs=3)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"- {job.get('title')} at {job.get('company')}")
    
    asyncio.run(test())


def run_indeed_test():
    """Run Indeed scraper test manually."""
    async def test():
        jobs = await fetch_indeed_jobs("React Developer", "Chennai", max_jobs=3)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"- {job.get('title')} at {job.get('company')}")
    
    asyncio.run(test())


if __name__ == "__main__":
    # Run manual tests
    print("Testing LinkedIn scraper...")
    run_linkedin_test()
    
    print("\nTesting Naukri scraper...")
    run_naukri_test()
    
    print("\nTesting Indeed scraper...")
    run_indeed_test()
    
    print("\nTesting full job fetching workflow...")
    asyncio.run(test_job_fetching()) 