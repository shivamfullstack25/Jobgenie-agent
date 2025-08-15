"""
Playwright Browser Automation Service
Browser automation with environment-based configuration
"""

import asyncio
from typing import Dict, Any, Optional, List
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from app.core.config import settings
import logging
import os

logger = logging.getLogger(__name__)

class PlaywrightService:
    """Browser automation service using Playwright"""
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        # Configuration from environment
        self.headless = settings.playwright_headless
        self.timeout = settings.playwright_timeout
        self.user_agent = settings.playwright_user_agent
        self.download_dir = settings.playwright_download_dir
        self.enable_tracing = settings.playwright_tracing
        self.enable_screenshots = settings.enable_screenshots
        self.screenshot_dir = settings.screenshot_dir
        
        # Browser settings
        self.browser_type = settings.browser_type
        self.viewport = {
            "width": settings.viewport_width,
            "height": settings.viewport_height
        }
        
        # Ensure directories exist
        self._ensure_directories()
        
        logger.info(f"Playwright service initialized - headless: {self.headless}")
    
    def _ensure_directories(self):
        """Ensure required directories exist"""
        directories = [
            self.download_dir,
            self.screenshot_dir,
            settings.temp_dir
        ]
        
        for directory in directories:
            try:
                os.makedirs(directory, exist_ok=True)
            except OSError as e:
                # Handle read-only filesystem gracefully
                if e.errno == 30:  # Read-only file system
                    logger.warning(f"Cannot create directory {directory}: read-only filesystem")
                else:
                    logger.warning(f"Cannot create directory {directory}: {e}")
    
    async def start_browser(self):
        """Start browser instance"""
        if self.browser:
            return
        
        try:
            self.playwright = await async_playwright().start()
            
            # Select browser type
            if self.browser_type == "firefox":
                browser_launcher = self.playwright.firefox
            elif self.browser_type == "webkit":
                browser_launcher = self.playwright.webkit
            else:
                browser_launcher = self.playwright.chromium
            
            # Launch browser
            self.browser = await browser_launcher.launch(
                headless=self.headless,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-extensions",
                    "--disable-gpu",
                ] if self.headless else []
            )
            
            # Create context
            self.context = await self.browser.new_context(
                viewport=self.viewport,
                user_agent=self.user_agent,
                accept_downloads=True,
                record_video_dir=None,  # Can be enabled if needed
            )
            
            # Enable tracing if configured
            if self.enable_tracing:
                await self.context.tracing.start(screenshots=True, snapshots=True)
            
            # Set default timeout
            self.context.set_default_timeout(self.timeout)
            
            logger.info("Browser started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise
    
    async def create_page(self) -> Page:
        """Create new page"""
        if not self.browser:
            await self.start_browser()
        
        page = await self.context.new_page()
        return page
    
    async def navigate_to_url(self, page: Page, url: str, wait_for_load: bool = True) -> bool:
        """Navigate to URL with error handling"""
        try:
            if wait_for_load:
                await page.goto(url, wait_until="domcontentloaded")
            else:
                await page.goto(url)
            
            if settings.debug:
                logger.debug(f"Navigated to: {url}")
            
            return True
            
        except Exception as e:
            logger.error(f"Navigation failed for {url}: {e}")
            return False
    
    async def take_screenshot(self, page: Page, name: str = "screenshot") -> Optional[str]:
        """Take screenshot if enabled"""
        if not self.enable_screenshots:
            return None
        
        try:
            screenshot_path = os.path.join(self.screenshot_dir, f"{name}.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            logger.debug(f"Screenshot saved: {screenshot_path}")
            return screenshot_path
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
            return None
    
    async def linkedin_login(self, email: str, password: str) -> bool:
        """Login to LinkedIn"""
        if not email or not password:
            logger.error("LinkedIn credentials not provided")
            return False
        
        try:
            page = await self.create_page()
            
            # Navigate to LinkedIn login
            await self.navigate_to_url(page, "https://www.linkedin.com/login")
            await asyncio.sleep(2)
            
            # Fill login form
            await page.fill("#username", email)
            await page.fill("#password", password)
            await page.click("button[type='submit']")
            
            # Wait for login completion
            await page.wait_for_load_state("networkidle")
            
            # Check if login was successful
            current_url = page.url
            if "feed" in current_url or "in/" in current_url:
                logger.info("LinkedIn login successful")
                await self.take_screenshot(page, "linkedin_login_success")
                return True
            else:
                logger.error("LinkedIn login failed")
                await self.take_screenshot(page, "linkedin_login_failed")
                return False
                
        except Exception as e:
            logger.error(f"LinkedIn login error: {e}")
            return False
    
    async def search_linkedin_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        """Search for jobs on LinkedIn"""
        jobs = []
        
        try:
            page = await self.create_page()
            
            # Navigate to LinkedIn jobs
            search_url = f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}"
            await self.navigate_to_url(page, search_url)
            
            # Wait for job listings to load
            await page.wait_for_selector(".job-search-card", timeout=10000)
            
            # Extract job information
            job_cards = await page.query_selector_all(".job-search-card")
            
            for i, card in enumerate(job_cards[:limit]):
                try:
                    # Extract job details
                    title_element = await card.query_selector(".base-search-card__title")
                    company_element = await card.query_selector(".base-search-card__subtitle")
                    location_element = await card.query_selector(".job-search-card__location")
                    link_element = await card.query_selector("a")
                    
                    if title_element and company_element:
                        job = {
                            "title": await title_element.inner_text(),
                            "company": await company_element.inner_text(),
                            "location": await location_element.inner_text() if location_element else "",
                            "url": await link_element.get_attribute("href") if link_element else "",
                            "platform": "linkedin"
                        }
                        jobs.append(job)
                        
                except Exception as e:
                    logger.warning(f"Error extracting job {i}: {e}")
                    continue
            
            logger.info(f"Found {len(jobs)} LinkedIn jobs")
            await self.take_screenshot(page, "linkedin_jobs_search")
            
        except Exception as e:
            logger.error(f"LinkedIn job search error: {e}")
        
        return jobs
    
    async def apply_to_job(self, job_url: str, resume_path: str, cover_letter: str) -> Dict[str, Any]:
        """Apply to job automatically"""
        result = {
            "success": False,
            "message": "",
            "screenshot": None
        }
        
        try:
            page = await self.create_page()
            
            # Navigate to job page
            if not await self.navigate_to_url(page, job_url):
                result["message"] = "Failed to navigate to job page"
                return result
            
            # Look for apply button
            apply_selectors = [
                ".jobs-apply-button",
                "[data-control-name='jobdetails_topcard_inapply']",
                "button:has-text('Apply')",
                "a:has-text('Apply')"
            ]
            
            apply_button = None
            for selector in apply_selectors:
                try:
                    apply_button = await page.wait_for_selector(selector, timeout=5000)
                    break
                except:
                    continue
            
            if not apply_button:
                result["message"] = "Apply button not found"
                result["screenshot"] = await self.take_screenshot(page, "apply_button_not_found")
                return result
            
            # Click apply button
            await apply_button.click()
            await asyncio.sleep(3)
            
            # Handle different application flows
            # This is a simplified version - would need platform-specific logic
            
            # Check for file upload
            file_input = await page.query_selector("input[type='file']")
            if file_input and resume_path and os.path.exists(resume_path):
                await file_input.set_input_files(resume_path)
                logger.info("Resume uploaded")
            
            # Check for cover letter field
            cover_letter_field = await page.query_selector("textarea[name*='cover'], textarea[id*='cover']")
            if cover_letter_field and cover_letter:
                await cover_letter_field.fill(cover_letter)
                logger.info("Cover letter filled")
            
            # Look for submit button
            submit_button = await page.query_selector("button[type='submit'], button:has-text('Submit')")
            if submit_button:
                # Take screenshot before submitting
                result["screenshot"] = await self.take_screenshot(page, "before_submit")
                
                # Note: In a real scenario, you might want to add a confirmation step
                # await submit_button.click()
                result["success"] = True
                result["message"] = "Application prepared (not submitted in demo mode)"
            else:
                result["message"] = "Submit button not found"
                result["screenshot"] = await self.take_screenshot(page, "submit_not_found")
            
        except Exception as e:
            logger.error(f"Job application error: {e}")
            result["message"] = f"Application error: {str(e)}"
            result["screenshot"] = await self.take_screenshot(page, "application_error")
        
        return result
    
    async def close(self):
        """Close browser and cleanup"""
        try:
            if self.enable_tracing and self.context:
                await self.context.tracing.stop(path="trace.zip")
            
            if self.context:
                await self.context.close()
            
            if self.browser:
                await self.browser.close()
            
            if self.playwright:
                await self.playwright.stop()
            
            logger.info("Browser closed successfully")
            
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

# Global Playwright service instance
playwright_service = PlaywrightService()

# Convenience functions
async def get_playwright_service() -> PlaywrightService:
    """Get Playwright service instance"""
    return playwright_service

async def cleanup_playwright_service():
    """Cleanup Playwright service"""
    await playwright_service.close()

def get_playwright_config():
    """Get Playwright configuration info (for debugging)"""
    return {
        "headless": settings.playwright_headless,
        "timeout": settings.playwright_timeout,
        "browser_type": settings.browser_type,
        "viewport": f"{settings.viewport_width}x{settings.viewport_height}",
        "screenshots_enabled": settings.enable_screenshots,
        "tracing_enabled": settings.playwright_tracing,
        "download_dir": settings.playwright_download_dir,
        "screenshot_dir": settings.screenshot_dir,
    } 