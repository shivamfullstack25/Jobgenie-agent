"""
Naukri.com job scraper using Playwright for browser automation.

Handles job search and data extraction from Naukri job postings with
localized Indian job market focus.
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


class NaukriScraper:
    """Naukri.com job scraper optimized for Indian job market."""
    
    def __init__(self):
        self.user_agent = UserAgent()
        self.max_jobs_per_search = 30  # Naukri allows more jobs per page
        self.base_url = "https://www.naukri.com"
    
    async def _create_browser_context(self, browser: Browser) -> BrowserContext:
        """Create browser context with India-specific settings."""
        context = await browser.new_context(
            user_agent=self.user_agent.random,
            viewport={"width": 1366, "height": 768},  # Common resolution in India
            locale="en-IN",
            timezone_id="Asia/Kolkata",
            extra_http_headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Cache-Control": "max-age=0",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )
        return context
    
    async def _wait_for_content(self, page: Page) -> None:
        """Wait for job content to load and simulate user behavior."""
        await asyncio.sleep(3)  # Initial wait for content
        
        # Scroll to trigger lazy loading
        await page.evaluate("window.scrollBy(0, 1000)")
        await asyncio.sleep(2)
        await page.evaluate("window.scrollBy(0, 1000)")
        await asyncio.sleep(2)
        
        # Scroll back to top
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)
    
    async def _extract_job_data(self, page: Page) -> List[Dict[str, Any]]:
        """Extract job data from Naukri search results page."""
        jobs = []
        
        try:
            # Wait for job listings container
            await page.wait_for_selector(".list", timeout=15000)
            
            # Get page content
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Find job articles
            job_articles = soup.find_all("article", {"class": re.compile(r"jobTuple.*")})
            
            if not job_articles:
                # Fallback to different selector
                job_articles = soup.find_all("div", {"class": re.compile(r"srp-jobtuple-wrapper")})
            
            logger.info(f"Found {len(job_articles)} job articles on Naukri")
            
            for article in job_articles[:self.max_jobs_per_search]:
                try:
                    job_data = await self._parse_job_article(article)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Failed to parse Naukri job article: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(jobs)} jobs from Naukri")
            
        except Exception as e:
            logger.error(f"Error extracting Naukri job data: {e}")
        
        return jobs
    
    async def _parse_job_article(self, article_soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Parse individual job article from Naukri."""
        try:
            # Extract job title
            title_elem = article_soup.find("a", {"class": re.compile(r"title.*")})
            if not title_elem:
                title_elem = article_soup.find("h3") or article_soup.find("h4")
            
            title = title_elem.get_text(strip=True) if title_elem else "Unknown Title"
            
            # Extract job link
            job_link = None
            if title_elem and title_elem.get("href"):
                job_link = title_elem.get("href")
                if job_link and not job_link.startswith("http"):
                    job_link = f"{self.base_url}{job_link}"
            
            # Extract company name
            company_elem = article_soup.find("a", {"class": re.compile(r"subTitle.*")})
            if not company_elem:
                company_elem = article_soup.find("div", {"class": re.compile(r"companyInfo.*")})
                if company_elem:
                    company_elem = company_elem.find("a")
            
            company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"
            
            # Extract experience
            exp_elem = article_soup.find("span", {"class": re.compile(r"ellipsis.*experience.*")})
            if not exp_elem:
                exp_elem = article_soup.find("div", string=re.compile(r"\d+.*years?", re.I))
            
            experience = exp_elem.get_text(strip=True) if exp_elem else None
            
            # Extract salary
            salary_elem = article_soup.find("span", {"class": re.compile(r"ellipsis.*salary.*")})
            if not salary_elem:
                salary_elem = article_soup.find("div", string=re.compile(r"₹|lakh|crore", re.I))
            
            salary = salary_elem.get_text(strip=True) if salary_elem else None
            
            # Extract location
            location_elem = article_soup.find("span", {"class": re.compile(r"ellipsis.*location.*")})
            if not location_elem:
                location_elem = article_soup.find("div", {"class": re.compile(r"locationsContainer.*")})
                if location_elem:
                    location_elem = location_elem.find("span")
            
            location = location_elem.get_text(strip=True) if location_elem else "India"
            
            # Extract skills/tags
            skills_container = article_soup.find("div", {"class": re.compile(r"tags.*")})
            skills = []
            if skills_container:
                skill_tags = skills_container.find_all("span", {"class": re.compile(r"tag.*")})
                skills = [tag.get_text(strip=True) for tag in skill_tags]
            
            # Extract posted date
            posted_elem = article_soup.find("span", {"class": re.compile(r".*date.*")})
            posted_date = posted_elem.get_text(strip=True) if posted_elem else None
            
            # Extract job description snippet
            desc_elem = article_soup.find("div", {"class": re.compile(r"job-description.*")})
            description = desc_elem.get_text(strip=True) if desc_elem else ""
            
            # Determine if remote
            remote = any(term in title.lower() or term in description.lower() 
                        for term in ["remote", "work from home", "wfh"])
            
            return {
                "title": title,
                "company": company,
                "location": location,
                "link": job_link,
                "platform": "naukri",
                "posted_date": posted_date,
                "job_type": None,  # Naukri doesn't clearly distinguish job types
                "description": description[:500],  # Limit description length
                "salary": salary,
                "experience_level": experience,
                "skills": skills,
                "remote": remote,
                "fit_score": 0.0,  # Will be calculated by AI agent
                "scraped_at": asyncio.get_event_loop().time(),
            }
            
        except Exception as e:
            logger.error(f"Error parsing Naukri job article: {e}")
            return None
    
    async def search_jobs(
        self,
        query: str,
        location: str = "India",
        experience: Optional[str] = None,
        salary_range: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for jobs on Naukri.com.
        
        Args:
            query: Search query (job title, skills, etc.)
            location: Job location (city or "India" for all locations)
            experience: Experience range (e.g., "0-1", "2-5", "5-10")
            salary_range: Salary range in lakhs (e.g., "3-6", "6-10")
        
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
                        "--disable-web-security",
                        "--no-first-run",
                    ]
                )
                
                context = await self._create_browser_context(browser)
                page = await context.new_page()
                
                try:
                    # Build search URL
                    search_url = self._build_search_url(query, location, experience, salary_range)
                    
                    logger.info(f"Searching Naukri jobs: {search_url}")
                    
                    # Navigate to search page
                    await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                    
                    # Handle potential popups or overlays
                    await self._handle_popups(page)
                    
                    # Wait for content to load
                    await self._wait_for_content(page)
                    
                    # Extract job data
                    jobs = await self._extract_job_data(page)
                    
                except Exception as e:
                    logger.error(f"Error during Naukri scraping: {e}")
                    
                finally:
                    await browser.close()
                    
        except Exception as e:
            logger.error(f"Failed to initialize browser for Naukri: {e}")
        
        return jobs
    
    def _build_search_url(
        self,
        query: str,
        location: str,
        experience: Optional[str] = None,
        salary_range: Optional[str] = None
    ) -> str:
        """Build Naukri job search URL."""
        # Naukri uses a different URL structure
        base_url = "https://www.naukri.com/jobs"
        
        # Clean and format query
        query_formatted = query.replace(" ", "-").lower()
        location_formatted = location.replace(" ", "-").lower()
        
        if location.lower() == "india":
            search_url = f"{base_url}-in-{query_formatted}"
        else:
            search_url = f"{base_url}-in-{location_formatted}-{query_formatted}"
        
        # Add query parameters
        params = {}
        
        if experience:
            # Map experience to Naukri format
            exp_map = {
                "0-1": "1", "1-2": "2", "2-5": "3", "5-10": "4", "10+": "5"
            }
            if experience in exp_map:
                params["experience"] = exp_map[experience]
        
        if salary_range:
            # Map salary to Naukri format (in lakhs)
            salary_map = {
                "0-3": "1", "3-6": "2", "6-10": "3", "10-15": "4", "15+": "5"
            }
            if salary_range in salary_map:
                params["salary"] = salary_map[salary_range]
        
        if params:
            search_url += "?" + urlencode(params)
        
        return search_url
    
    async def _handle_popups(self, page: Page) -> None:
        """Handle Naukri popups and overlays."""
        try:
            # Common popup selectors
            popup_selectors = [
                ".crossIcon",  # Generic close button
                "[data-ga-track='Web Engage Exit Intent']",  # Exit intent popup
                ".loginContainer .close",  # Login popup close
                "#modal .close",  # Modal close
            ]
            
            for selector in popup_selectors:
                try:
                    element = await page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.click()
                        await asyncio.sleep(1)
                        logger.debug(f"Closed popup with selector: {selector}")
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Popup handling completed: {e}")


# Main scraping function for external use
async def fetch_naukri_jobs(
    query: str,
    location: str = "India", 
    max_jobs: int = 25,
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Fetch jobs from Naukri.com with the specified parameters.
    
    Args:
        query: Job search query
        location: Job location
        max_jobs: Maximum number of jobs to return
        **kwargs: Additional search parameters
    
    Returns:
        List of job dictionaries
    """
    scraper = NaukriScraper()
    scraper.max_jobs_per_search = min(max_jobs, 30)  # Naukri limit
    
    try:
        jobs = await scraper.search_jobs(
            query=query,
            location=location,
            experience=kwargs.get("experience"),
            salary_range=kwargs.get("salary_range")
        )
        
        logger.info(f"Naukri scraper returned {len(jobs)} jobs for query: {query}")
        return jobs[:max_jobs]  # Ensure we don't exceed requested limit
        
    except Exception as e:
        logger.error(f"Naukri job fetching failed: {e}")
        return []


# Utility function for testing
async def test_naukri_scraper():
    """Test function for Naukri scraper."""
    jobs = await fetch_naukri_jobs(
        query="Java Developer",
        location="Bangalore",
        max_jobs=5
    )
    
    print(f"Found {len(jobs)} jobs on Naukri:")
    for job in jobs:
        print(f"- {job['title']} at {job['company']} ({job['location']})")
        if job.get('salary'):
            print(f"  Salary: {job['salary']}")
        if job.get('skills'):
            print(f"  Skills: {', '.join(job['skills'][:3])}")
    
    return jobs


if __name__ == "__main__":
    asyncio.run(test_naukri_scraper()) 