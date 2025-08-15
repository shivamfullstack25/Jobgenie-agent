"""
Indeed.com job scraper using Playwright for browser automation.

Handles job search and data extraction from Indeed job postings with
global job market support and localization.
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


class IndeedScraper:
    """Indeed.com job scraper with global market support."""
    
    def __init__(self, country: str = "in"):
        self.user_agent = UserAgent()
        self.max_jobs_per_search = 20  # Indeed shows fewer jobs per page
        self.country = country.lower()
        self.base_url = f"https://{country}.indeed.com" if country != "us" else "https://www.indeed.com"
    
    async def _create_browser_context(self, browser: Browser) -> BrowserContext:
        """Create browser context with locale-specific settings."""
        locale_map = {
            "in": "en-IN",
            "us": "en-US", 
            "uk": "en-GB",
            "au": "en-AU",
            "ca": "en-CA"
        }
        
        timezone_map = {
            "in": "Asia/Kolkata",
            "us": "America/New_York",
            "uk": "Europe/London", 
            "au": "Australia/Sydney",
            "ca": "America/Toronto"
        }
        
        context = await browser.new_context(
            user_agent=self.user_agent.random,
            viewport={"width": 1440, "height": 900},
            locale=locale_map.get(self.country, "en-US"),
            timezone_id=timezone_map.get(self.country, "America/New_York"),
            extra_http_headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": f"{locale_map.get(self.country, 'en-US')},en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )
        return context
    
    async def _wait_for_content(self, page: Page) -> None:
        """Wait for job content to load and simulate user interaction."""
        await asyncio.sleep(3)  # Initial wait
        
        # Scroll to load more content
        await page.evaluate("window.scrollBy(0, 800)")
        await asyncio.sleep(2)
        await page.evaluate("window.scrollBy(0, 800)")
        await asyncio.sleep(2)
        
        # Scroll back to top
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)
    
    async def _extract_job_data(self, page: Page) -> List[Dict[str, Any]]:
        """Extract job data from Indeed search results page."""
        jobs = []
        
        try:
            # Wait for search results
            search_selectors = [
                "[data-jk]",  # Job keys
                ".jobsearch-SerpJobCard",  # Job cards
                ".slider_container",  # Results container
                ".job_seen_beacon"  # Alternative selector
            ]
            
            selector_found = None
            for selector in search_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=10000)
                    selector_found = selector
                    break
                except:
                    continue
            
            if not selector_found:
                logger.warning("Could not find job results on Indeed page")
                return jobs
            
            # Get page content
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Find job cards with multiple selectors
            job_cards = (
                soup.find_all("div", {"data-jk": True}) or
                soup.find_all("div", {"class": re.compile(r"jobsearch.*")}) or
                soup.find_all("div", {"class": re.compile(r"job_seen_beacon")})
            )
            
            logger.info(f"Found {len(job_cards)} job cards on Indeed")
            
            for card in job_cards[:self.max_jobs_per_search]:
                try:
                    job_data = await self._parse_job_card(card)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Failed to parse Indeed job card: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(jobs)} jobs from Indeed")
            
        except Exception as e:
            logger.error(f"Error extracting Indeed job data: {e}")
        
        return jobs
    
    async def _parse_job_card(self, card_soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Parse individual job card from Indeed."""
        try:
            # Extract job title
            title_selectors = [
                "h2 a span[title]",
                "h2 a",
                ".jobTitle a",
                "[data-testid='job-title'] a"
            ]
            
            title_elem = None
            title = "Unknown Title"
            
            for selector in title_selectors:
                title_elem = card_soup.select_one(selector)
                if title_elem:
                    title = title_elem.get("title") or title_elem.get_text(strip=True)
                    break
            
            # Extract job link
            job_link = None
            if title_elem and title_elem.get("href"):
                job_link = title_elem.get("href")
                if job_link and not job_link.startswith("http"):
                    job_link = f"{self.base_url}{job_link}"
            
            # Extract company name
            company_selectors = [
                ".companyName a",
                ".companyName span",
                "[data-testid='company-name'] a",
                "[data-testid='company-name']"
            ]
            
            company = "Unknown Company"
            for selector in company_selectors:
                company_elem = card_soup.select_one(selector)
                if company_elem:
                    company = company_elem.get_text(strip=True)
                    break
            
            # Extract location
            location_selectors = [
                ".companyLocation",
                "[data-testid='job-location']",
                ".locationsContainer"
            ]
            
            location = "Unknown Location"
            for selector in location_selectors:
                location_elem = card_soup.select_one(selector)
                if location_elem:
                    location = location_elem.get_text(strip=True)
                    break
            
            # Extract salary
            salary_selectors = [
                ".salary-snippet",
                ".estimated-salary",
                "[data-testid='job-salary']"
            ]
            
            salary = None
            for selector in salary_selectors:
                salary_elem = card_soup.select_one(selector)
                if salary_elem:
                    salary = salary_elem.get_text(strip=True)
                    break
            
            # Extract job summary/description
            summary_selectors = [
                ".summary",
                ".job-snippet", 
                "[data-testid='job-snippet']"
            ]
            
            description = ""
            for selector in summary_selectors:
                summary_elem = card_soup.select_one(selector)
                if summary_elem:
                    description = summary_elem.get_text(strip=True)
                    break
            
            # Extract posted date
            date_selectors = [
                ".date",
                "[data-testid='job-age']",
                ".dateLabel"
            ]
            
            posted_date = None
            for selector in date_selectors:
                date_elem = card_soup.select_one(selector)
                if date_elem:
                    posted_date = date_elem.get_text(strip=True)
                    break
            
            # Extract job type (full-time, part-time, etc.)
            job_type_elem = card_soup.select_one(".jobTypeLabel")
            job_type = job_type_elem.get_text(strip=True) if job_type_elem else None
            
            # Check for remote work
            remote_indicators = ["remote", "work from home", "telecommute", "wfh"]
            remote = any(
                indicator in text.lower() 
                for text in [title, description, location]
                for indicator in remote_indicators
            )
            
            # Extract rating if available
            rating_elem = card_soup.select_one(".ratingNumber")
            rating = rating_elem.get_text(strip=True) if rating_elem else None
            
            return {
                "title": title,
                "company": company,
                "location": location,
                "link": job_link,
                "platform": "indeed",
                "posted_date": posted_date,
                "job_type": job_type,
                "description": description[:500],  # Limit description length
                "salary": salary,
                "experience_level": None,  # Indeed doesn't always show this clearly
                "remote": remote,
                "rating": rating,
                "fit_score": 0.0,  # Will be calculated by AI agent
                "scraped_at": asyncio.get_event_loop().time(),
            }
            
        except Exception as e:
            logger.error(f"Error parsing Indeed job card: {e}")
            return None
    
    async def search_jobs(
        self,
        query: str,
        location: str = "",
        radius: int = 25,
        job_type: Optional[str] = None,
        salary_min: Optional[int] = None,
        sort_by: str = "relevance"
    ) -> List[Dict[str, Any]]:
        """
        Search for jobs on Indeed.
        
        Args:
            query: Search query (job title, skills, etc.)
            location: Job location (city, state, country)
            radius: Search radius in miles/km
            job_type: Job type (fulltime, parttime, contract, etc.)
            salary_min: Minimum salary filter
            sort_by: Sort order (relevance, date)
        
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-setuid-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-blink-features=AutomationControlled",
                        "--no-first-run",
                    ]
                )
                
                context = await self._create_browser_context(browser)
                page = await context.new_page()
                
                # Add stealth measures
                await page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined,
                    });
                """)
                
                try:
                    # Build search URL
                    search_url = self._build_search_url(
                        query, location, radius, job_type, salary_min, sort_by
                    )
                    
                    logger.info(f"Searching Indeed jobs: {search_url}")
                    
                    # Navigate to search page
                    await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                    
                    # Handle potential popups
                    await self._handle_popups(page)
                    
                    # Wait for content to load
                    await self._wait_for_content(page)
                    
                    # Extract job data
                    jobs = await self._extract_job_data(page)
                    
                except Exception as e:
                    logger.error(f"Error during Indeed scraping: {e}")
                    
                finally:
                    await browser.close()
                    
        except Exception as e:
            logger.error(f"Failed to initialize browser for Indeed: {e}")
        
        return jobs
    
    def _build_search_url(
        self,
        query: str,
        location: str,
        radius: int,
        job_type: Optional[str],
        salary_min: Optional[int],
        sort_by: str
    ) -> str:
        """Build Indeed job search URL."""
        search_url = f"{self.base_url}/jobs"
        
        params = {
            "q": query,
            "l": location,
            "radius": str(radius),
        }
        
        # Add job type filter
        if job_type:
            job_type_map = {
                "fulltime": "fulltime",
                "parttime": "parttime", 
                "contract": "contract",
                "temporary": "temporary",
                "internship": "internship"
            }
            if job_type.lower() in job_type_map:
                params["jt"] = job_type_map[job_type.lower()]
        
        # Add salary filter
        if salary_min:
            params["salary"] = str(salary_min)
        
        # Add sort parameter
        if sort_by == "date":
            params["sort"] = "date"
        
        # Add additional filters for better results
        params["fromage"] = "14"  # Jobs from last 14 days
        
        return f"{search_url}?{urlencode(params)}"
    
    async def _handle_popups(self, page: Page) -> None:
        """Handle Indeed popups and overlays."""
        try:
            # Common popup and overlay selectors
            popup_selectors = [
                "#popover-close-button",  # Privacy popup
                ".popover-foreground .icl-Button",  # General popup close
                "[aria-label='close']",  # Close button
                ".pn07XEd",  # Specific popup close
            ]
            
            for selector in popup_selectors:
                try:
                    element = await page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.click()
                        await asyncio.sleep(1)
                        logger.debug(f"Closed Indeed popup with selector: {selector}")
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Indeed popup handling completed: {e}")


# Main scraping function for external use
async def fetch_indeed_jobs(
    query: str,
    location: str = "",
    max_jobs: int = 20,
    country: str = "in",
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Fetch jobs from Indeed with the specified parameters.
    
    Args:
        query: Job search query
        location: Job location
        max_jobs: Maximum number of jobs to return
        country: Country code (in, us, uk, au, ca)
        **kwargs: Additional search parameters
    
    Returns:
        List of job dictionaries
    """
    scraper = IndeedScraper(country=country)
    scraper.max_jobs_per_search = min(max_jobs, 20)  # Indeed limit
    
    try:
        jobs = await scraper.search_jobs(
            query=query,
            location=location,
            radius=kwargs.get("radius", 25),
            job_type=kwargs.get("job_type"),
            salary_min=kwargs.get("salary_min"),
            sort_by=kwargs.get("sort_by", "relevance")
        )
        
        logger.info(f"Indeed scraper returned {len(jobs)} jobs for query: {query}")
        return jobs[:max_jobs]  # Ensure we don't exceed requested limit
        
    except Exception as e:
        logger.error(f"Indeed job fetching failed: {e}")
        return []


# Utility function for testing
async def test_indeed_scraper():
    """Test function for Indeed scraper."""
    jobs = await fetch_indeed_jobs(
        query="Python Developer",
        location="Mumbai",
        max_jobs=5,
        country="in"
    )
    
    print(f"Found {len(jobs)} jobs on Indeed:")
    for job in jobs:
        print(f"- {job['title']} at {job['company']} ({job['location']})")
        if job.get('salary'):
            print(f"  Salary: {job['salary']}")
        if job.get('rating'):
            print(f"  Company Rating: {job['rating']}")
    
    return jobs


if __name__ == "__main__":
    asyncio.run(test_indeed_scraper()) 