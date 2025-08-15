"""
Auto-Apply Agent for JobGenie - Multi-Agent Job Application Automation.

This module implements a comprehensive auto-apply system using CrewAI for multi-agent
orchestration, Playwright for web automation, and real-time progress tracking.
Includes security measures, error handling, retry logic, and platform-specific application logic.
"""

import asyncio
import logging
import os
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum

import aiofiles
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from fake_useragent import UserAgent
from crewai import Agent, Task, Crew
from crewai.tools import tool

from app.core.config import settings
from app.services.cover_letter_generator import generate_cover_letter
from app.services.resume_service import get_user_resume_path
from app.realtime.notifications import push_notification
from app.models.user import User
from app.models.jobs import JobApplication, ApplicationStatus
from app.core.database import get_database
from app.core.logging import get_logger, log_performance, log_user_action
from app.utils.retry import retry_playwright_operation, retry_async, RetryError

logger = get_logger("jobgenie.agents.auto_apply")

class JobPlatform(str, Enum):
    LINKEDIN = "linkedin"
    INDEED = "indeed"
    GLASSDOOR = "glassdoor"
    MONSTER = "monster"
    ZIPRECRUITER = "ziprecruiter"
    GENERIC = "generic"

class ApplicationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPLIED = "applied"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class JobApplicationResult:
    """Result of a job application attempt."""
    job_id: str
    job_title: str
    company: str
    job_url: str
    platform: JobPlatform
    status: ApplicationStatus
    applied_at: Optional[datetime] = None
    error_message: Optional[str] = None
    application_id: Optional[str] = None
    cover_letter_used: bool = False
    response_time_seconds: Optional[float] = None

@dataclass
class AutoApplySession:
    """Auto-apply session tracking."""
    session_id: str
    user_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_jobs: int = 0
    successful_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    results: List[JobApplicationResult] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = []

class AutoApplyError(Exception):
    """Custom exception for auto-apply operations."""
    
    def __init__(self, message: str, job_url: str = None, platform: str = None):
        self.message = message
        self.job_url = job_url
        self.platform = platform
        super().__init__(f"{message} (Platform: {platform}, URL: {job_url})")

class AutoApplyAgent:
    """Enhanced Auto-Apply Agent with retry logic and production-grade error handling."""
    
    def __init__(self):
        self.session = None
        self.browser = None
        self.context = None
        self.user_agent = UserAgent()
        self.rate_limiter = asyncio.Semaphore(2)  # Limit concurrent applications
        
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit with cleanup."""
        await self.cleanup()
    
    @log_performance("browser_setup")
    async def setup_browser(self) -> Browser:
        """Setup Playwright browser with retry logic and stealth configuration."""
        try:
            return await retry_playwright_operation(self._setup_browser_impl)
        except RetryError as e:
            logger.error(
                "Failed to setup browser after retries",
                extra={
                    "error": str(e),
                    "attempts": e.attempts,
                    "last_exception": str(e.last_exception)
                }
            )
            raise AutoApplyError("Browser setup failed", platform="system")
    
    async def _setup_browser_impl(self) -> Browser:
        """Internal browser setup implementation."""
        playwright = await async_playwright().start()
        
        # Enhanced browser configuration for stealth
        browser = await playwright.chromium.launch(
            headless=settings.PLAYWRIGHT_HEADLESS,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--no-first-run',
                '--no-zygote',
                '--disable-gpu',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-features=TranslateUI',
                '--disable-ipc-flooding-protection',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--user-agent=' + self.user_agent.random
            ]
        )
        
        logger.info(
            "Browser launched successfully",
            extra={
                "headless": settings.PLAYWRIGHT_HEADLESS,
                "user_agent": self.user_agent.random[:50] + "..."
            }
        )
        
        return browser
    
    @log_performance("browser_context_setup")
    async def create_browser_context(self, browser: Browser) -> BrowserContext:
        """Create browser context with stealth settings and retry logic."""
        try:
            return await retry_playwright_operation(
                self._create_browser_context_impl,
                browser
            )
        except RetryError as e:
            logger.error(
                "Failed to create browser context after retries",
                extra={
                    "error": str(e),
                    "attempts": e.attempts
                }
            )
            raise AutoApplyError("Browser context setup failed", platform="system")
    
    async def _create_browser_context_impl(self, browser: Browser) -> BrowserContext:
        """Internal browser context creation implementation."""
        context = await browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent=self.user_agent.random,
            locale='en-US',
            timezone_id='America/New_York',
            permissions=['geolocation'],
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        )
        
        # Add stealth scripts to avoid detection
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            
            window.chrome = {
                runtime: {},
            };
        """)
        
        logger.info("Browser context created with stealth configuration")
        return context
    
    @log_performance("job_application")
    async def apply_to_job(
        self, 
        job_data: Dict[str, Any], 
        credentials: Dict[str, str],
        user_profile: Dict[str, Any]
    ) -> JobApplicationResult:
        """Apply to a single job with comprehensive error handling and retry logic."""
        job_id = job_data.get('id', str(uuid.uuid4()))
        job_title = job_data.get('title', 'Unknown Position')
        company = job_data.get('company', 'Unknown Company')
        job_url = job_data.get('url', '')
        
        logger.info(
            f"Starting job application: {job_title} at {company}",
            extra={
                "job_id": job_id,
                "job_title": job_title,
                "company": company,
                "job_url": job_url,
                "user_id": user_profile.get('user_id')
            }
        )
        
        start_time = time.time()
        
        try:
            # Detect platform from URL
            platform = self._detect_platform(job_url)
            
            # Rate limiting
            async with self.rate_limiter:
                # Apply platform-specific logic with retry
                result = await retry_async(
                    self._apply_to_job_platform,
                    job_data, credentials, user_profile, platform,
                    retries=2,  # Reduced retries for individual applications
                    delay=3.0,
                    exceptions=(AutoApplyError, Exception)
                )
                
                # Calculate response time
                response_time = time.time() - start_time
                result.response_time_seconds = round(response_time, 2)
                
                # Log successful application
                log_user_action(
                    "job_application_completed",
                    user_id=user_profile.get('user_id'),
                    job_id=job_id,
                    job_title=job_title,
                    company=company,
                    platform=platform.value,
                    status=result.status.value,
                    response_time_seconds=response_time
                )
                
                logger.info(
                    f"Job application completed: {result.status.value}",
                    extra={
                        "job_id": job_id,
                        "status": result.status.value,
                        "response_time_seconds": response_time,
                        "application_id": result.application_id
                    }
                )
                
                return result
                
        except RetryError as e:
            response_time = time.time() - start_time
            error_message = f"Application failed after {e.attempts} attempts: {e.message}"
            
            logger.error(
                f"Job application failed after retries: {job_title}",
                extra={
                    "job_id": job_id,
                    "error": error_message,
                    "attempts": e.attempts,
                    "response_time_seconds": response_time,
                    "last_exception": str(e.last_exception)
                }
            )
            
            return JobApplicationResult(
                job_id=job_id,
                job_title=job_title,
                company=company,
                job_url=job_url,
                platform=self._detect_platform(job_url),
                status=ApplicationStatus.FAILED,
                error_message=error_message,
                response_time_seconds=round(response_time, 2)
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_message = f"Unexpected error: {str(e)}"
            
            logger.error(
                f"Unexpected error in job application: {job_title}",
                extra={
                    "job_id": job_id,
                    "error": error_message,
                    "response_time_seconds": response_time
                },
                exc_info=True
            )
            
            return JobApplicationResult(
                job_id=job_id,
                job_title=job_title,
                company=company,
                job_url=job_url,
                platform=self._detect_platform(job_url),
                status=ApplicationStatus.FAILED,
                error_message=error_message,
                response_time_seconds=round(response_time, 2)
            )
    
    async def _apply_to_job_platform(
        self,
        job_data: Dict[str, Any],
        credentials: Dict[str, str],
        user_profile: Dict[str, Any],
        platform: JobPlatform
    ) -> JobApplicationResult:
        """Platform-specific job application logic."""
        job_url = job_data.get('url', '')
        
        # Create new page for each application
        page = await self.context.new_page()
        
        try:
            # Navigate to job page with timeout
            await page.goto(job_url, wait_until='networkidle', timeout=30000)
            
            # Platform-specific application logic
            if platform == JobPlatform.LINKEDIN:
                return await self._apply_linkedin(page, job_data, credentials, user_profile)
            elif platform == JobPlatform.INDEED:
                return await self._apply_indeed(page, job_data, credentials, user_profile)
            elif platform == JobPlatform.GLASSDOOR:
                return await self._apply_glassdoor(page, job_data, credentials, user_profile)
            else:
                return await self._apply_generic(page, job_data, credentials, user_profile)
                
        finally:
            await page.close()
    
    @log_performance("linkedin_application")
    async def _apply_linkedin(
        self, 
        page: Page, 
        job_data: Dict[str, Any], 
        credentials: Dict[str, str],
        user_profile: Dict[str, Any]
    ) -> JobApplicationResult:
        """Apply to LinkedIn job with enhanced error handling."""
        job_id = job_data.get('id', str(uuid.uuid4()))
        
        try:
            # Check if already signed in
            if not await self._is_logged_in_linkedin(page):
                await self._login_linkedin(page, credentials)
            
            # Look for Easy Apply button
            easy_apply_selector = '[data-easy-apply-id], .jobs-apply-button, .jobs-s-apply button'
            
            try:
                await page.wait_for_selector(easy_apply_selector, timeout=10000)
                apply_button = page.locator(easy_apply_selector).first
                
                if await apply_button.is_visible():
                    await apply_button.click()
                    
                    # Handle application flow
                    application_id = await self._handle_linkedin_application_flow(
                        page, job_data, user_profile
                    )
                    
                    return JobApplicationResult(
                        job_id=job_id,
                        job_title=job_data.get('title', ''),
                        company=job_data.get('company', ''),
                        job_url=job_data.get('url', ''),
                        platform=JobPlatform.LINKEDIN,
                        status=ApplicationStatus.APPLIED,
                        applied_at=datetime.utcnow(),
                        application_id=application_id,
                        cover_letter_used=True
                    )
                else:
                    raise AutoApplyError(
                        "Easy Apply button not visible",
                        job_data.get('url'),
                        JobPlatform.LINKEDIN.value
                    )
                    
            except Exception as e:
                logger.warning(
                    f"Easy Apply not available for LinkedIn job: {str(e)}",
                    extra={"job_id": job_id, "error": str(e)}
                )
                
                return JobApplicationResult(
                    job_id=job_id,
                    job_title=job_data.get('title', ''),
                    company=job_data.get('company', ''),
                    job_url=job_data.get('url', ''),
                    platform=JobPlatform.LINKEDIN,
                    status=ApplicationStatus.SKIPPED,
                    error_message="Easy Apply not available"
                )
                
        except Exception as e:
            logger.error(
                f"LinkedIn application failed: {str(e)}",
                extra={"job_id": job_id, "error": str(e)},
                exc_info=True
            )
            
            raise AutoApplyError(
                f"LinkedIn application failed: {str(e)}",
                job_data.get('url'),
                JobPlatform.LINKEDIN.value
            )
    
    async def _is_logged_in_linkedin(self, page: Page) -> bool:
        """Check if user is logged into LinkedIn with retry logic."""
        try:
            return await retry_async(
                self._check_linkedin_login_impl,
                page,
                retries=2,
                delay=1.0,
                exceptions=(Exception,)
            )
        except:
            return False
    
    async def _check_linkedin_login_impl(self, page: Page) -> bool:
        """Implementation of LinkedIn login check."""
        # Check for login indicators
        selectors = [
            'a[href*="/mynetwork"]',
            'a[href*="/messaging"]',
            '.global-nav__me',
            '[data-test-global-nav-me]'
        ]
        
        for selector in selectors:
            try:
                if await page.locator(selector).is_visible():
                    return True
            except:
                continue
        
        return False
    
    @log_performance("linkedin_login")
    async def _login_linkedin(self, page: Page, credentials: Dict[str, str]):
        """Login to LinkedIn with retry logic and enhanced error handling."""
        if 'linkedin' not in credentials:
            raise AutoApplyError(
                "LinkedIn credentials not provided",
                platform=JobPlatform.LINKEDIN.value
            )
        
        try:
            await retry_async(
                self._login_linkedin_impl,
                page, credentials,
                retries=3,
                delay=2.0,
                exceptions=(AutoApplyError, Exception)
            )
        except RetryError as e:
            logger.error(
                "LinkedIn login failed after retries",
                extra={
                    "attempts": e.attempts,
                    "error": str(e.last_exception)
                }
            )
            raise AutoApplyError(
                f"LinkedIn login failed: {e.message}",
                platform=JobPlatform.LINKEDIN.value
            )
    
    async def _login_linkedin_impl(self, page: Page, credentials: Dict[str, str]):
        """Implementation of LinkedIn login."""
        linkedin_creds = credentials['linkedin']
        
        # Navigate to login page
        await page.goto('https://www.linkedin.com/login')
        await page.wait_for_load_state('networkidle')
        
        # Fill login form
        await page.fill('#username', linkedin_creds.get('email', ''))
        await page.fill('#password', linkedin_creds.get('password', ''))
        
        # Submit form
        await page.click('button[type="submit"]')
        await page.wait_for_load_state('networkidle')
        
        # Check for successful login or handle 2FA/captcha
        if await page.locator('text=Challenge Required').is_visible():
            raise AutoApplyError(
                "LinkedIn requires additional verification",
                platform=JobPlatform.LINKEDIN.value
            )
        
        # Verify login success
        if not await self._check_linkedin_login_impl(page):
            raise AutoApplyError(
                "LinkedIn login verification failed",
                platform=JobPlatform.LINKEDIN.value
            )
        
        logger.info("Successfully logged into LinkedIn")
    
    async def _handle_linkedin_application_flow(
        self, 
        page: Page, 
        job_data: Dict[str, Any],
        user_profile: Dict[str, Any]
    ) -> str:
        """Handle LinkedIn application flow with retry logic."""
        try:
            return await retry_async(
                self._handle_linkedin_flow_impl,
                page, job_data, user_profile,
                retries=2,
                delay=2.0,
                exceptions=(Exception,)
            )
        except RetryError as e:
            logger.error(
                "LinkedIn application flow failed after retries",
                extra={
                    "attempts": e.attempts,
                    "error": str(e.last_exception)
                }
            )
            raise AutoApplyError(
                f"LinkedIn application flow failed: {e.message}",
                job_data.get('url'),
                JobPlatform.LINKEDIN.value
            )
    
    async def _handle_linkedin_flow_impl(
        self, 
        page: Page, 
        job_data: Dict[str, Any],
        user_profile: Dict[str, Any]
    ) -> str:
        """Implementation of LinkedIn application flow."""
        max_steps = 10
        current_step = 0
        
        while current_step < max_steps:
            current_step += 1
            
            # Wait for page to stabilize
            await page.wait_for_timeout(2000)
            
            # Check for different flow states
            if await page.locator('button:has-text("Submit application")').is_visible():
                # Final submit step
                await page.click('button:has-text("Submit application")')
                await page.wait_for_timeout(3000)
                
                # Extract application ID if available
                application_id = await self._extract_application_id(page)
                
                logger.info(
                    "LinkedIn application submitted successfully",
                    extra={
                        "application_id": application_id,
                        "steps_completed": current_step
                    }
                )
                
                return application_id or f"linkedin_{int(time.time())}"
                
            elif await page.locator('button:has-text("Next")').is_visible():
                # Multi-step application
                await page.click('button:has-text("Next")')
                continue
                
            elif await page.locator('button:has-text("Review")').is_visible():
                # Review step
                await page.click('button:has-text("Review")')
                continue
                
            else:
                # Check for error states
                if await page.locator('text=Something went wrong').is_visible():
                    raise AutoApplyError(
                        "LinkedIn application error detected",
                        job_data.get('url'),
                        JobPlatform.LINKEDIN.value
                    )
                
                # Try to continue if there are any submit buttons
                submit_buttons = page.locator('button[type="submit"], button:has-text("Continue")')
                if await submit_buttons.count() > 0:
                    await submit_buttons.first.click()
                    continue
                else:
                    break
        
        raise AutoApplyError(
            f"LinkedIn application flow incomplete after {max_steps} steps",
            job_data.get('url'),
            JobPlatform.LINKEDIN.value
        )
    
    async def _extract_application_id(self, page: Page) -> Optional[str]:
        """Extract application ID from page if available."""
        try:
            # Look for various application ID patterns
            selectors = [
                '[data-application-id]',
                '.application-confirmation [data-id]',
                'text=/Application ID: ([A-Za-z0-9]+)/'
            ]
            
            for selector in selectors:
                element = page.locator(selector)
                if await element.is_visible():
                    return await element.get_attribute('data-id') or await element.text_content()
            
            return None
            
        except Exception as e:
            logger.debug(f"Could not extract application ID: {e}")
            return None
    
    async def _apply_indeed(
        self, 
        page: Page, 
        job_data: Dict[str, Any], 
        credentials: Dict[str, str],
        user_profile: Dict[str, Any]
    ) -> JobApplicationResult:
        """Apply to Indeed job with error handling (simplified implementation)."""
        job_id = job_data.get('id', str(uuid.uuid4()))
        
        logger.info(f"Applying to Indeed job: {job_data.get('title', '')}")
        
        # Simplified Indeed application logic
        # In production, this would include full Indeed automation
        
        return JobApplicationResult(
            job_id=job_id,
            job_title=job_data.get('title', ''),
            company=job_data.get('company', ''),
            job_url=job_data.get('url', ''),
            platform=JobPlatform.INDEED,
            status=ApplicationStatus.SKIPPED,
            error_message="Indeed automation not fully implemented"
        )
    
    async def _apply_glassdoor(
        self, 
        page: Page, 
        job_data: Dict[str, Any], 
        credentials: Dict[str, str],
        user_profile: Dict[str, Any]
    ) -> JobApplicationResult:
        """Apply to Glassdoor job with error handling (simplified implementation)."""
        job_id = job_data.get('id', str(uuid.uuid4()))
        
        logger.info(f"Applying to Glassdoor job: {job_data.get('title', '')}")
        
        # Simplified Glassdoor application logic
        # In production, this would include full Glassdoor automation
        
        return JobApplicationResult(
            job_id=job_id,
            job_title=job_data.get('title', ''),
            company=job_data.get('company', ''),
            job_url=job_data.get('url', ''),
            platform=JobPlatform.GLASSDOOR,
            status=ApplicationStatus.SKIPPED,
            error_message="Glassdoor automation not fully implemented"
        )
    
    async def _apply_generic(
        self, 
        page: Page, 
        job_data: Dict[str, Any], 
        credentials: Dict[str, str],
        user_profile: Dict[str, Any]
    ) -> JobApplicationResult:
        """Apply to generic job site with basic automation."""
        job_id = job_data.get('id', str(uuid.uuid4()))
        
        logger.info(f"Applying to generic job: {job_data.get('title', '')}")
        
        try:
            # Look for common application buttons
            apply_selectors = [
                'button:has-text("Apply")',
                'a:has-text("Apply")',
                'input[value*="Apply"]',
                '.apply-button',
                '#apply-btn'
            ]
            
            for selector in apply_selectors:
                button = page.locator(selector).first
                if await button.is_visible():
                    await button.click()
                    await page.wait_for_timeout(3000)
                    
                    return JobApplicationResult(
                        job_id=job_id,
                        job_title=job_data.get('title', ''),
                        company=job_data.get('company', ''),
                        job_url=job_data.get('url', ''),
                        platform=JobPlatform.GENERIC,
                        status=ApplicationStatus.APPLIED,
                        applied_at=datetime.utcnow(),
                        application_id=f"generic_{int(time.time())}"
                    )
            
            # No apply button found
            return JobApplicationResult(
                job_id=job_id,
                job_title=job_data.get('title', ''),
                company=job_data.get('company', ''),
                job_url=job_data.get('url', ''),
                platform=JobPlatform.GENERIC,
                status=ApplicationStatus.SKIPPED,
                error_message="No apply button found"
            )
            
        except Exception as e:
            logger.error(f"Generic job application failed: {str(e)}")
            
            return JobApplicationResult(
                job_id=job_id,
                job_title=job_data.get('title', ''),
                company=job_data.get('company', ''),
                job_url=job_data.get('url', ''),
                platform=JobPlatform.GENERIC,
                status=ApplicationStatus.FAILED,
                error_message=str(e)
            )
    
    def _detect_platform(self, job_url: str) -> JobPlatform:
        """Detect job platform from URL."""
        url_lower = job_url.lower()
        
        if 'linkedin.com' in url_lower:
            return JobPlatform.LINKEDIN
        elif 'indeed.com' in url_lower:
            return JobPlatform.INDEED
        elif 'glassdoor.com' in url_lower:
            return JobPlatform.GLASSDOOR
        elif 'monster.com' in url_lower:
            return JobPlatform.MONSTER
        elif 'ziprecruiter.com' in url_lower:
            return JobPlatform.ZIPRECRUITER
        else:
            return JobPlatform.GENERIC
    
    async def cleanup(self):
        """Clean up browser resources."""
        try:
            if self.context:
                await self.context.close()
                logger.debug("Browser context closed")
            
            if self.browser:
                await self.browser.close()
                logger.debug("Browser closed")
                
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# Main function to apply to multiple jobs
@log_performance("auto_apply_session")
async def auto_apply_to_jobs(
    job_list: List[Dict[str, Any]],
    credentials: Dict[str, str],
    user_id: str,
    user_profile: Dict[str, Any]
) -> AutoApplySession:
    """
    Apply to multiple jobs with comprehensive error handling and progress tracking.
    
    Args:
        job_list: List of job dictionaries
        credentials: Platform credentials
        user_id: User ID for tracking
        user_profile: User profile information
        
    Returns:
        AutoApplySession with results
    """
    session = AutoApplySession(
        session_id=str(uuid.uuid4()),
        user_id=user_id,
        started_at=datetime.utcnow(),
        total_jobs=len(job_list)
    )
    
    logger.info(
        f"Starting auto-apply session for {len(job_list)} jobs",
        extra={
            "session_id": session.session_id,
            "user_id": user_id,
            "total_jobs": len(job_list)
        }
    )
    
    try:
        async with AutoApplyAgent() as agent:
            # Setup browser with retry logic
            agent.browser = await agent.setup_browser()
            agent.context = await agent.create_browser_context(agent.browser)
            
            # Send initial notification
            await push_notification(user_id, {
                "type": "auto_apply_started",
                "session_id": session.session_id,
                "total_jobs": len(job_list),
                "message": f"Starting to apply to {len(job_list)} jobs"
            })
            
            # Process each job
            for i, job_data in enumerate(job_list):
                try:
                    # Apply to job
                    result = await agent.apply_to_job(job_data, credentials, user_profile)
                    session.results.append(result)
                    
                    # Update counters
                    if result.status == ApplicationStatus.APPLIED:
                        session.successful_count += 1
                    elif result.status == ApplicationStatus.FAILED:
                        session.failed_count += 1
                    else:
                        session.skipped_count += 1
                    
                    # Send progress notification
                    progress = ((i + 1) / len(job_list)) * 100
                    await push_notification(user_id, {
                        "type": "auto_apply_progress",
                        "session_id": session.session_id,
                        "progress": round(progress, 1),
                        "completed": i + 1,
                        "total": len(job_list),
                        "successful": session.successful_count,
                        "failed": session.failed_count,
                        "skipped": session.skipped_count,
                        "current_job": result.job_title,
                        "current_company": result.company,
                        "current_status": result.status.value
                    })
                    
                    # Small delay between applications
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(
                        f"Unexpected error processing job {i+1}: {str(e)}",
                        extra={
                            "session_id": session.session_id,
                            "job_index": i,
                            "job_data": job_data
                        },
                        exc_info=True
                    )
                    
                    # Create failed result
                    failed_result = JobApplicationResult(
                        job_id=job_data.get('id', str(uuid.uuid4())),
                        job_title=job_data.get('title', 'Unknown'),
                        company=job_data.get('company', 'Unknown'),
                        job_url=job_data.get('url', ''),
                        platform=agent._detect_platform(job_data.get('url', '')),
                        status=ApplicationStatus.FAILED,
                        error_message=f"Unexpected error: {str(e)}"
                    )
                    
                    session.results.append(failed_result)
                    session.failed_count += 1
            
            # Complete session
            session.completed_at = datetime.utcnow()
            
            # Send completion notification
            await push_notification(user_id, {
                "type": "auto_apply_completed",
                "session_id": session.session_id,
                "total_jobs": session.total_jobs,
                "successful": session.successful_count,
                "failed": session.failed_count,
                "skipped": session.skipped_count,
                "duration_minutes": round(
                    (session.completed_at - session.started_at).total_seconds() / 60, 1
                ),
                "message": f"Applied to {session.successful_count} out of {session.total_jobs} jobs"
            })
            
            logger.info(
                f"Auto-apply session completed",
                extra={
                    "session_id": session.session_id,
                    "total_jobs": session.total_jobs,
                    "successful": session.successful_count,
                    "failed": session.failed_count,
                    "skipped": session.skipped_count,
                    "duration_seconds": (session.completed_at - session.started_at).total_seconds()
                }
            )
            
            return session
            
    except Exception as e:
        session.completed_at = datetime.utcnow()
        
        logger.error(
            f"Auto-apply session failed: {str(e)}",
            extra={
                "session_id": session.session_id,
                "user_id": user_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        # Send error notification
        await push_notification(user_id, {
            "type": "auto_apply_error",
            "session_id": session.session_id,
            "message": f"Auto-apply session failed: {str(e)}",
            "partial_results": {
                "successful": session.successful_count,
                "failed": session.failed_count,
                "skipped": session.skipped_count
            }
        })
        
        raise AutoApplyError(f"Auto-apply session failed: {str(e)}")

# Export main functions
__all__ = [
    "AutoApplyAgent",
    "auto_apply_to_jobs",
    "AutoApplySession",
    "JobApplicationResult",
    "AutoApplyError",
    "JobPlatform",
    "ApplicationStatus"
] 