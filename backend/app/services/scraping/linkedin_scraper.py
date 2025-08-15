"""
LinkedIn job scraper using Playwright for browser automation.

Handles job search and data extraction from LinkedIn job postings with
anti-bot measures and robust error handling.
"""

import asyncio
import logging
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlencode, quote_plus
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from fake_useragent import UserAgent
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """LinkedIn job scraper with advanced bot detection avoidance."""
    
    def __init__(self):
        self.user_agent = UserAgent()
        self.max_jobs_per_search = 25  # Reasonable limit to avoid rate limiting
        self.request_delay = (2, 5)  # Random delay between requests (seconds)
    
    async def _create_browser_context(self, browser: Browser) -> BrowserContext:
        """Create browser context with realistic settings."""
        context = await browser.new_context(
            user_agent=self.user_agent.random,
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )
        return context
    
    async def _wait_and_scroll(self, page: Page) -> None:
        """Simulate human-like scrolling behavior."""
        await asyncio.sleep(2)  # Initial wait
        
        # Scroll down gradually
        for i in range(3):
            await page.evaluate("window.scrollBy(0, window.innerHeight / 3)")
            await asyncio.sleep(1)
        
        # Scroll back to top
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)
    
    async def _extract_job_data(self, page: Page) -> List[Dict[str, Any]]:
        """Extract job data from LinkedIn search results page."""
        jobs = []
        
        try:
            # Wait for job listings to load
            await page.wait_for_selector("[data-testid='job-search-result-list']", timeout=10000)
            
            # Get page content for BeautifulSoup parsing
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Find job cards
            job_cards = soup.find_all("div", {"class": re.compile(r"base-card.*job")})
            
            for card in job_cards[:self.max_jobs_per_search]:
                try:
                    job_data = await self._parse_job_card(card, page)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Failed to parse job card: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(jobs)} jobs from LinkedIn")
            
        except Exception as e:
            logger.error(f"Error extracting job data: {e}")
        
        return jobs
    
    async def _parse_job_card(self, card_soup: BeautifulSoup, page: Page) -> Optional[Dict[str, Any]]:
        """Parse individual job card data."""
        try:
            # Extract job title
            title_elem = card_soup.find("h3", {"class": re.compile(r"base-search-card__title")})
            title = title_elem.get_text(strip=True) if title_elem else "Unknown Title"
            
            # Extract company name
            company_elem = card_soup.find("h4", {"class": re.compile(r"base-search-card__subtitle")})
            company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"
            
            # Extract location
            location_elem = card_soup.find("span", {"class": re.compile(r"job-search-card__location")})
            location = location_elem.get_text(strip=True) if location_elem else "Unknown Location"
            
            # Extract job link
            link_elem = card_soup.find("a", {"class": re.compile(r"base-card__full-link")})
            job_link = link_elem.get("href") if link_elem else None
            
            # Clean job link
            if job_link and not job_link.startswith("http"):
                job_link = f"https://www.linkedin.com{job_link}"
            
            # Extract additional metadata
            metadata_elem = card_soup.find("span", {"class": re.compile(r"job-search-card__listdate")})
            posted_date = metadata_elem.get_text(strip=True) if metadata_elem else None
            
            # Extract job type/level if available
            job_type_elem = card_soup.find("span", {"class": re.compile(r"job-search-card__job-insight")})
            job_type = job_type_elem.get_text(strip=True) if job_type_elem else None
            
            return {
                "title": title,
                "company": company,
                "location": location,
                "link": job_link,
                "platform": "linkedin",
                "posted_date": posted_date,
                "job_type": job_type,
                "description": "",  # Will be populated if we fetch job details
                "salary": None,
                "experience_level": None,
                "remote": "remote" in location.lower() if location else False,
                "fit_score": 0.0,  # Will be calculated by AI agent
                "scraped_at": asyncio.get_event_loop().time(),
            }
            
        except Exception as e:
            logger.error(f"Error parsing job card: {e}")
            return None
    
    async def search_jobs(
        self, 
        query: str, 
        location: str = "India",
        job_type: Optional[str] = None,
        experience_level: Optional[str] = None,
        remote: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Search for jobs on LinkedIn.
        
        Args:
            query: Search query (job title, skills, etc.)
            location: Job location
            job_type: Job type filter (fulltime, parttime, contract, etc.)
            experience_level: Experience level (internship, entry, associate, mid, senior, director, executive)
            remote: Include remote jobs
        
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        try:
            async with async_playwright() as p:
                # Launch browser in headless mode
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-setuid-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-accelerated-2d-canvas",
                        "--no-first-run",
                        "--no-zygote",
                        "--disable-gpu",
                    ]
                )
                
                context = await self._create_browser_context(browser)
                page = await context.new_page()
                
                try:
                    # Build LinkedIn job search URL
                    search_url = self._build_search_url(
                        query, location, job_type, experience_level, remote
                    )
                    
                    logger.info(f"Searching LinkedIn jobs: {search_url}")
                    
                    # Navigate to LinkedIn jobs page
                    await page.goto(search_url, wait_until="networkidle", timeout=30000)
                    
                    # Handle potential bot detection
                    await self._handle_bot_detection(page)
                    
                    # Wait and scroll to simulate human behavior
                    await self._wait_and_scroll(page)
                    
                    # Extract job data
                    jobs = await self._extract_job_data(page)
                    
                except Exception as e:
                    logger.error(f"Error during LinkedIn scraping: {e}")
                    
                finally:
                    await browser.close()
                    
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
        
        return jobs
    
    def _build_search_url(
        self,
        query: str,
        location: str,
        job_type: Optional[str] = None,
        experience_level: Optional[str] = None,
        remote: bool = False
    ) -> str:
        """Build LinkedIn job search URL with parameters."""
        base_url = "https://www.linkedin.com/jobs/search/"
        
        params = {
            "keywords": query,
            "location": location,
            "refresh": "true",
            "sortBy": "R",  # Sort by relevance
        }
        
        # Add job type filter
        if job_type:
            job_type_map = {
                "fulltime": "F",
                "parttime": "P", 
                "contract": "C",
                "temporary": "T",
                "internship": "I",
                "volunteer": "V"
            }
            if job_type.lower() in job_type_map:
                params["f_JT"] = job_type_map[job_type.lower()]
        
        # Add experience level filter
        if experience_level:
            exp_level_map = {
                "internship": "1",
                "entry": "2", 
                "associate": "3",
                "mid": "4",
                "senior": "5",
                "director": "6",
                "executive": "7"
            }
            if experience_level.lower() in exp_level_map:
                params["f_E"] = exp_level_map[experience_level.lower()]
        
        # Add remote work filter
        if remote:
            params["f_WT"] = "2"  # Remote work
        
        return f"{base_url}?{urlencode(params)}"
    
    async def _handle_bot_detection(self, page: Page) -> None:
        """Handle potential LinkedIn bot detection."""
        try:
            # Check for challenge page
            if "challenge" in page.url.lower() or "security" in page.url.lower():
                logger.warning("LinkedIn bot detection triggered")
                await asyncio.sleep(5)
                return
            
            # Check for rate limiting message
            rate_limit_selectors = [
                "text=Too many requests",
                "text=Please try again later",
                "[data-testid='rate-limit']"
            ]
            
            for selector in rate_limit_selectors:
                try:
                    element = await page.wait_for_selector(selector, timeout=2000)
                    if element:
                        logger.warning("LinkedIn rate limiting detected")
                        await asyncio.sleep(10)
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Bot detection check completed: {e}")


# Main scraping function for external use
async def fetch_linkedin_jobs(
    query: str, 
    location: str = "India",
    max_jobs: int = 20,
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Fetch jobs from LinkedIn with the specified parameters.
    
    Args:
        query: Job search query
        location: Job location
        max_jobs: Maximum number of jobs to return
        **kwargs: Additional search parameters
    
    Returns:
        List of job dictionaries
    """
    scraper = LinkedInScraper()
    scraper.max_jobs_per_search = min(max_jobs, 25)  # LinkedIn limit
    
    try:
        jobs = await scraper.search_jobs(
            query=query,
            location=location,
            job_type=kwargs.get("job_type"),
            experience_level=kwargs.get("experience_level"),
            remote=kwargs.get("remote", False)
        )
        
        logger.info(f"LinkedIn scraper returned {len(jobs)} jobs for query: {query}")
        return jobs[:max_jobs]  # Ensure we don't exceed requested limit
        
    except Exception as e:
        logger.error(f"LinkedIn job fetching failed: {e}")
        return []


# Utility function for testing
async def test_linkedin_scraper():
    """Test function for LinkedIn scraper."""
    jobs = await fetch_linkedin_jobs(
        query="Python Developer",
        location="Bangalore, India",
        max_jobs=5
    )
    
    print(f"Found {len(jobs)} jobs:")
    for job in jobs:
        print(f"- {job['title']} at {job['company']} ({job['location']})")
    
    return jobs


if __name__ == "__main__":
    asyncio.run(test_linkedin_scraper()) 