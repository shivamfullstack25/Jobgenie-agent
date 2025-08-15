"""Tests for AI agent functionality."""

import pytest
from unittest.mock import patch, AsyncMock

from app.agents.cover_letter_agent import generate_cover_letter
from app.agents.job_matching_agent import match_jobs, fetch_jobs
from app.agents.resume_insights_agent import generate_resume_insights
from app.agents.orchestration import run_full_jobgenie_flow


# Mock resume text for testing
MOCK_RESUME_TEXT = """
John Doe
Email: john.doe@example.com
Phone: +1 (555) 123-4567

EXPERIENCE
Senior Software Engineer at TechCorp (2020-2024)
- Developed scalable web applications using Python and FastAPI
- Led a team of 5 engineers
- Implemented CI/CD pipelines reducing deployment time by 50%

Software Engineer at StartupXYZ (2018-2020)
- Built REST APIs and microservices
- Worked with React frontend and PostgreSQL database

EDUCATION
B.S. Computer Science, University of Technology (2018)

SKILLS
Python, FastAPI, React, PostgreSQL, AWS, Docker, Kubernetes
"""

MOCK_JOB_DESCRIPTION = """
Senior Backend Engineer

We are looking for an experienced backend engineer to join our team.

Requirements:
- 4+ years of Python development experience
- Experience with FastAPI or Django
- Knowledge of PostgreSQL and Redis
- AWS cloud experience
- Strong problem-solving skills

Responsibilities:
- Design and implement scalable backend services
- Collaborate with frontend team
- Optimize database performance
- Deploy and maintain cloud infrastructure
"""


class TestAgentFunctionality:
    """Test AI agents with mocked LLM responses."""
    
    @pytest.mark.asyncio
    @patch('app.agents.base_agent.create_base_llm')
    async def test_resume_insights_generation(self, mock_llm):
        """Test resume insights generation."""
        # Mock LLM response
        mock_chain = AsyncMock()
        mock_chain.arun.return_value = '''
        {
            "strengths": ["Strong Python experience", "Leadership skills", "DevOps knowledge"],
            "weaknesses": ["Limited frontend experience", "No mobile development", "Missing certification"],
            "suggested_roles": ["Senior Backend Engineer", "DevOps Engineer", "Tech Lead"],
            "experience_level": "senior",
            "key_skills": ["Python", "FastAPI", "AWS", "Docker", "Leadership"],
            "industry_fit": ["Technology", "Software Development", "Cloud Services"],
            "improvement_suggestions": ["Get AWS certification", "Learn mobile development", "Improve frontend skills"]
        }
        '''
        
        with patch('langchain.chains.LLMChain') as mock_llm_chain:
            mock_llm_chain.return_value = mock_chain
            
            result = await generate_resume_insights(MOCK_RESUME_TEXT)
            
            # Verify response structure
            assert isinstance(result, dict)
            assert "strengths" in result
            assert "weaknesses" in result
            assert "suggested_roles" in result
            assert "experience_level" in result
            assert "key_skills" in result
            
            # Verify content
            assert len(result["strengths"]) > 0
            assert len(result["suggested_roles"]) > 0
            assert result["experience_level"] in ["junior", "mid", "senior", "executive"]
    
    @pytest.mark.asyncio
    @patch('app.agents.base_agent.create_base_llm')
    async def test_cover_letter_generation(self, mock_llm):
        """Test cover letter generation."""
        mock_chain = AsyncMock()
        mock_chain.arun.return_value = """
Dear Hiring Manager,

I am writing to express my strong interest in the Senior Backend Engineer position at your company. With over 6 years of experience in Python development and a proven track record of building scalable web applications, I am confident I would be a valuable addition to your team.

In my current role as Senior Software Engineer at TechCorp, I have successfully developed scalable web applications using Python and FastAPI, directly aligning with your requirements. My experience leading a team of 5 engineers has honed my collaboration and leadership skills, which would be essential for working closely with your frontend team.

My technical expertise includes extensive work with PostgreSQL and AWS cloud services, as mentioned in your job requirements. Additionally, I have implemented CI/CD pipelines that reduced deployment time by 50%, demonstrating my ability to optimize and maintain cloud infrastructure.

I am excited about the opportunity to contribute to your team and would welcome the chance to discuss how my experience and skills can benefit your organization.

Sincerely,
John Doe
        """.strip()
        
        with patch('langchain.chains.LLMChain') as mock_llm_chain:
            mock_llm_chain.return_value = mock_chain
            
            result = await generate_cover_letter(MOCK_RESUME_TEXT, MOCK_JOB_DESCRIPTION, "John Doe")
            
            # Verify response
            assert isinstance(result, str)
            assert len(result) > 100  # Should be a substantial letter
            assert "John Doe" in result
            assert "Senior Backend Engineer" in result or "backend" in result.lower()
    
    def test_job_fetching(self):
        """Test job fetching functionality."""
        # Test with no preferences
        jobs = fetch_jobs({})
        assert isinstance(jobs, list)
        assert len(jobs) > 0
        
        # Verify job structure
        for job in jobs:
            assert "title" in job
            assert "company" in job
            assert "description" in job
            assert "requirements" in job
            assert "location" in job
            assert "remote" in job
        
        # Test with remote preference
        remote_jobs = fetch_jobs({"remote_only": True})
        assert all(job["remote"] for job in remote_jobs)
        
        # Test with location preference
        sf_jobs = fetch_jobs({"location": "San Francisco"})
        assert all("San Francisco" in job["location"] for job in sf_jobs)
    
    @pytest.mark.asyncio
    @patch('app.agents.base_agent.create_base_llm')
    async def test_job_matching(self, mock_llm):
        """Test job matching with scoring."""
        # Mock LLM to return scores
        mock_chain = AsyncMock()
        mock_chain.arun.side_effect = ["85", "72", "90", "78"]  # Mock scores for different jobs
        
        with patch('langchain.chains.LLMChain') as mock_llm_chain:
            mock_llm_chain.return_value = mock_chain
            
            result = await match_jobs(MOCK_RESUME_TEXT, {})
            
            # Verify response
            assert isinstance(result, list)
            assert len(result) > 0
            
            # Verify scoring and sorting
            for job in result:
                assert "match_score" in job
                assert 0 <= job["match_score"] <= 100
            
            # Should be sorted by score (highest first)
            scores = [job["match_score"] for job in result]
            assert scores == sorted(scores, reverse=True)
    
    @pytest.mark.asyncio
    @patch('app.agents.base_agent.create_base_llm')
    async def test_full_orchestration_flow(self, mock_llm):
        """Test the full JobGenie orchestration flow."""
        # Mock all LLM responses
        mock_chain = AsyncMock()
        
        # Mock insights response
        insights_response = '''
        {
            "strengths": ["Python expertise", "Leadership"],
            "weaknesses": ["Limited frontend"],
            "suggested_roles": ["Senior Engineer"],
            "experience_level": "senior",
            "key_skills": ["Python", "FastAPI"],
            "industry_fit": ["Technology"],
            "improvement_suggestions": ["Learn React"]
        }
        '''
        
        # Mock cover letter response
        cover_letter_response = "Mock cover letter content for testing."
        
        # Mock job scoring responses
        job_scores = ["85", "72", "90"]
        
        mock_chain.arun.side_effect = [insights_response] + job_scores + [cover_letter_response]
        
        with patch('langchain.chains.LLMChain') as mock_llm_chain:
            mock_llm_chain.return_value = mock_chain
            
            result = await run_full_jobgenie_flow(
                MOCK_RESUME_TEXT, 
                MOCK_JOB_DESCRIPTION, 
                {"remote_only": True}
            )
            
            # Verify response structure
            assert isinstance(result, dict)
            assert "insights" in result
            assert "job_matches" in result
            assert "cover_letter" in result
            assert "status" in result
            
            # Verify status
            assert result["status"] == "success"
            
            # Verify insights
            insights = result["insights"]
            assert "strengths" in insights
            assert "suggested_roles" in insights
            
            # Verify job matches
            job_matches = result["job_matches"]
            assert isinstance(job_matches, list)
            
            # Verify cover letter
            cover_letter = result["cover_letter"]
            assert isinstance(cover_letter, str)
            assert len(cover_letter) > 0


class TestAgentErrorHandling:
    """Test error handling in AI agents."""
    
    @pytest.mark.asyncio
    async def test_insights_error_handling(self):
        """Test insights generation error handling."""
        with patch('app.agents.base_agent.create_base_llm') as mock_llm:
            mock_llm.side_effect = Exception("API Error")
            
            result = await generate_resume_insights(MOCK_RESUME_TEXT)
            
            # Should return error response with default structure
            assert isinstance(result, dict)
            assert "error" in result
            assert "strengths" in result
            assert result["strengths"] == ["Unable to analyze"]
    
    @pytest.mark.asyncio
    async def test_cover_letter_error_handling(self):
        """Test cover letter generation error handling."""
        with patch('app.agents.base_agent.create_base_llm') as mock_llm:
            mock_llm.side_effect = Exception("API Error")
            
            result = await generate_cover_letter(MOCK_RESUME_TEXT, MOCK_JOB_DESCRIPTION)
            
            # Should return fallback cover letter
            assert isinstance(result, str)
            assert "could not be automatically generated" in result
    
    @pytest.mark.asyncio
    async def test_job_matching_error_handling(self):
        """Test job matching error handling."""
        with patch('app.agents.base_agent.create_base_llm') as mock_llm:
            mock_llm.side_effect = Exception("API Error")
            
            result = await match_jobs(MOCK_RESUME_TEXT, {})
            
            # Should return unscored jobs as fallback
            assert isinstance(result, list)
            # Jobs should still be returned even if scoring fails 