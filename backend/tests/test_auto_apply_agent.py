"""Tests for auto-apply agent functionality."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.agents.auto_apply_agent import (
    auto_apply_job,
    auto_apply_multiple_jobs,
    validate_job_url,
    get_job_details
)


# Mock credentials for testing
MOCK_CREDENTIALS = {
    "email": "test@example.com",
    "password": "test_password"
}

# Mock job URLs
MOCK_LINKEDIN_URL = "https://www.linkedin.com/jobs/view/123456789"
MOCK_INDEED_URL = "https://www.indeed.com/viewjob?jk=abc123def"
MOCK_INVALID_URL = "https://example.com/job/123"


class TestAutoApplyAgent:
    """Test auto-apply agent functionality."""
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    @patch('app.agents.auto_apply_agent.send_application_notification')
    async def test_auto_apply_job_success(self, mock_email, mock_playwright):
        """Test successful job application."""
        # Mock Playwright browser
        mock_browser = AsyncMock()
        mock_page = AsyncMock()
        mock_browser.new_page.return_value = mock_page
        mock_playwright.return_value.__aenter__.return_value.chromium.launch.return_value = mock_browser
        
        # Mock successful login and application
        mock_page.url = "https://www.linkedin.com/feed"  # Successful login
        mock_page.query_selector.return_value = AsyncMock()  # Easy Apply button found
        
        # Mock email notification
        mock_email.return_value = 200
        
        result = await auto_apply_job(MOCK_LINKEDIN_URL, MOCK_CREDENTIALS)
        
        # Verify result
        assert result["status"] == "applied"
        assert result["job_url"] == MOCK_LINKEDIN_URL
        assert "message" in result
        
        # Verify browser interactions
        mock_page.goto.assert_any_call("https://www.linkedin.com/login")
        mock_page.goto.assert_any_call(MOCK_LINKEDIN_URL)
        mock_page.fill.assert_any_call("#username", MOCK_CREDENTIALS["email"])
        mock_page.fill.assert_any_call("#password", MOCK_CREDENTIALS["password"])
        
        # Verify email notification was sent
        mock_email.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    async def test_auto_apply_job_login_failed(self, mock_playwright):
        """Test job application with login failure."""
        # Mock Playwright browser
        mock_browser = AsyncMock()
        mock_page = AsyncMock()
        mock_browser.new_page.return_value = mock_page
        mock_playwright.return_value.__aenter__.return_value.chromium.launch.return_value = mock_browser
        
        # Mock failed login (still on login page)
        mock_page.url = "https://www.linkedin.com/login"
        
        result = await auto_apply_job(MOCK_LINKEDIN_URL, MOCK_CREDENTIALS)
        
        # Verify failure result
        assert result["status"] == "login_failed"
        assert result["job_url"] == MOCK_LINKEDIN_URL
        assert "error" in result
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    async def test_auto_apply_job_no_easy_apply(self, mock_playwright):
        """Test job application when Easy Apply button is not found."""
        # Mock Playwright browser
        mock_browser = AsyncMock()
        mock_page = AsyncMock()
        mock_browser.new_page.return_value = mock_page
        mock_playwright.return_value.__aenter__.return_value.chromium.launch.return_value = mock_browser
        
        # Mock successful login but no Easy Apply button
        mock_page.url = "https://www.linkedin.com/feed"
        mock_page.query_selector.return_value = None  # No Easy Apply button
        
        result = await auto_apply_job(MOCK_LINKEDIN_URL, MOCK_CREDENTIALS)
        
        # Verify result
        assert result["status"] == "no_easy_apply"
        assert result["job_url"] == MOCK_LINKEDIN_URL
        assert "error" in result
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    async def test_auto_apply_job_exception(self, mock_playwright):
        """Test job application with exception."""
        # Mock Playwright to raise exception
        mock_playwright.side_effect = Exception("Browser error")
        
        result = await auto_apply_job(MOCK_LINKEDIN_URL, MOCK_CREDENTIALS)
        
        # Verify failure result
        assert result["status"] == "failed"
        assert result["job_url"] == MOCK_LINKEDIN_URL
        assert "error" in result
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.auto_apply_job')
    async def test_auto_apply_multiple_jobs(self, mock_auto_apply):
        """Test applying to multiple jobs."""
        # Mock individual job application results
        mock_auto_apply.side_effect = [
            {"job_url": MOCK_LINKEDIN_URL, "status": "applied", "message": "Success"},
            {"job_url": MOCK_INDEED_URL, "status": "failed", "error": "Error"},
        ]
        
        job_urls = [MOCK_LINKEDIN_URL, MOCK_INDEED_URL]
        result = await auto_apply_multiple_jobs(job_urls, MOCK_CREDENTIALS)
        
        # Verify result
        assert result["total_jobs"] == 2
        assert result["success_count"] == 1
        assert result["failure_count"] == 1
        assert len(result["applied"]) == 1
        assert len(result["failed"]) == 1
        assert result["applied"][0]["status"] == "applied"
        assert result["failed"][0]["status"] == "failed"
        
        # Verify auto_apply_job was called for each URL
        assert mock_auto_apply.call_count == 2
    
    def test_validate_job_url(self):
        """Test job URL validation."""
        # Valid URLs
        assert validate_job_url("https://www.linkedin.com/jobs/view/123") == True
        assert validate_job_url("https://linkedin.com/jobs/view/123") == True
        assert validate_job_url("https://www.indeed.com/viewjob?jk=123") == True
        assert validate_job_url("https://www.naukri.com/job-listings/123") == True
        
        # Invalid URLs
        assert validate_job_url("https://example.com/job/123") == False
        assert validate_job_url("https://google.com") == False
        assert validate_job_url("invalid-url") == False
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    async def test_get_job_details(self, mock_playwright):
        """Test job details extraction."""
        # Mock Playwright browser
        mock_browser = AsyncMock()
        mock_page = AsyncMock()
        mock_browser.new_page.return_value = mock_page
        mock_playwright.return_value.__aenter__.return_value.chromium.launch.return_value = mock_browser
        
        # Mock page content
        mock_page.text_content.return_value = "Senior Software Engineer"
        mock_company_element = AsyncMock()
        mock_company_element.text_content.return_value = "TechCorp Inc"
        mock_page.query_selector.return_value = mock_company_element
        
        result = await get_job_details(MOCK_LINKEDIN_URL)
        
        # Verify result
        assert result["title"] == "Senior Software Engineer"
        assert result["company"] == "TechCorp Inc"
        assert result["url"] == MOCK_LINKEDIN_URL
        
        # Verify browser interactions
        mock_page.goto.assert_called_once_with(MOCK_LINKEDIN_URL)
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    async def test_get_job_details_exception(self, mock_playwright):
        """Test job details extraction with exception."""
        # Mock Playwright to raise exception
        mock_playwright.side_effect = Exception("Browser error")
        
        result = await get_job_details(MOCK_LINKEDIN_URL)
        
        # Verify fallback result
        assert result["title"] == "Unknown Job"
        assert result["company"] == "Unknown Company"
        assert result["url"] == MOCK_LINKEDIN_URL


class TestAutoApplyValidation:
    """Test validation functions."""
    
    def test_validate_job_url_edge_cases(self):
        """Test edge cases for URL validation."""
        # Empty string
        assert validate_job_url("") == False
        
        # None
        assert validate_job_url(None) == False if validate_job_url.__code__.co_argcount > 0 else True
        
        # Malformed URL
        assert validate_job_url("not-a-url") == False
        
        # URL without protocol
        assert validate_job_url("linkedin.com/jobs/view/123") == False


class TestAutoApplyIntegration:
    """Integration tests for auto-apply functionality."""
    
    @pytest.mark.asyncio
    @patch('app.agents.auto_apply_agent.async_playwright')
    @patch('app.services.notifications.email_service.send_application_notification')
    async def test_full_auto_apply_flow(self, mock_email, mock_playwright):
        """Test complete auto-apply flow."""
        # Mock Playwright components
        mock_browser = AsyncMock()
        mock_page = AsyncMock()
        mock_browser.new_page.return_value = mock_page
        mock_context_manager = AsyncMock()
        mock_context_manager.__aenter__.return_value.chromium.launch.return_value = mock_browser
        mock_playwright.return_value = mock_context_manager
        
        # Mock successful flow
        mock_page.url = "https://www.linkedin.com/feed"
        mock_page.query_selector.return_value = AsyncMock()  # Easy Apply button
        mock_email.return_value = 200
        
        # Test single job application
        result = await auto_apply_job(MOCK_LINKEDIN_URL, MOCK_CREDENTIALS)
        
        assert result["status"] == "applied"
        mock_email.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_validate_multiple_urls(self):
        """Test validation of multiple URLs."""
        urls = [
            "https://www.linkedin.com/jobs/view/123",
            "https://invalid-site.com/job/456",
            "https://www.indeed.com/viewjob?jk=789"
        ]
        
        results = []
        for url in urls:
            is_valid = await validate_job_url(url)
            results.append((url, is_valid))
        
        # Should have 2 valid URLs and 1 invalid
        valid_count = sum(1 for _, is_valid in results if is_valid)
        assert valid_count == 2


@pytest.mark.asyncio
async def test_auto_apply_error_handling():
    """Test error handling in auto-apply functions."""
    # Test with invalid credentials
    invalid_credentials = {"email": "", "password": ""}
    result = await auto_apply_job(MOCK_LINKEDIN_URL, invalid_credentials)
    
    # Should handle gracefully
    assert "status" in result
    assert result["status"] in ["failed", "login_failed"] 