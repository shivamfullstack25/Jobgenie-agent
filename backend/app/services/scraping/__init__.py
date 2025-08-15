"""
Job scraping services for LinkedIn, Naukri, and Indeed.

This module provides web scraping capabilities for job boards with:
- Playwright-based browser automation
- User agent rotation for anti-bot measures
- Rate limiting and retry mechanisms
- Structured job data extraction
- Error handling and logging
"""

from .linkedin_scraper import fetch_linkedin_jobs
from .naukri_scraper import fetch_naukri_jobs
from .indeed_scraper import fetch_indeed_jobs
from .cache import get_cached_jobs, set_cached_jobs, clear_job_cache

__all__ = [
    "fetch_linkedin_jobs",
    "fetch_naukri_jobs", 
    "fetch_indeed_jobs",
    "get_cached_jobs",
    "set_cached_jobs",
    "clear_job_cache",
] 