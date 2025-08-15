"""
Agent Service Client
HTTP client for communicating with the AI Agent microservice
Uses environment variables for configuration
"""

import asyncio
import httpx
from typing import Dict, Any, Optional, List
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class AgentClientError(Exception):
    """Custom exception for agent client errors"""
    pass

class AgentClient:
    """HTTP client for Agent service communication"""
    
    def __init__(self):
        self.base_url = settings.agent_base_url
        self.api_key = settings.agent_api_key
        self.timeout = settings.agent_timeout
        self.retry_attempts = settings.agent_retry_attempts
        
        # HTTP client configuration
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "X-API-Key": self.api_key,
                "Content-Type": "application/json",
                "User-Agent": f"JobGenie-Backend/{settings.app_version}",
            }
        )
        
        logger.info(f"Agent client initialized with base URL: {self.base_url}")
    
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        retry_count: int = 0
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic"""
        url = f"{endpoint}"
        
        try:
            if settings.debug:
                logger.debug(f"Agent request: {method} {url} with data: {data}")
            
            # Make request based on method
            if method.upper() == "GET":
                response = await self.client.get(url, params=data)
            elif method.upper() == "POST":
                if files:
                    response = await self.client.post(url, data=data, files=files)
                else:
                    response = await self.client.post(url, json=data)
            elif method.upper() == "PUT":
                response = await self.client.put(url, json=data)
            elif method.upper() == "DELETE":
                response = await self.client.delete(url)
            else:
                raise AgentClientError(f"Unsupported HTTP method: {method}")
            
            # Check response status
            response.raise_for_status()
            
            # Parse JSON response
            result = response.json()
            
            if settings.debug:
                logger.debug(f"Agent response: {result}")
            
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"Agent HTTP error: {e}")
            
            # Retry logic for transient errors
            if retry_count < self.retry_attempts and isinstance(e, (httpx.ConnectError, httpx.TimeoutException)):
                retry_count += 1
                await asyncio.sleep(2 ** retry_count)  # Exponential backoff
                return await self._make_request(method, endpoint, data, files, retry_count)
            
            raise AgentClientError(f"Agent service error: {e}")
        
        except Exception as e:
            logger.error(f"Unexpected agent client error: {e}")
            raise AgentClientError(f"Unexpected error: {e}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check agent service health"""
        return await self._make_request("GET", "/health")
    
    async def analyze_resume(self, resume_content: str, analysis_type: str = "comprehensive") -> Dict[str, Any]:
        """Analyze resume content"""
        data = {
            "resume_content": resume_content,
            "analysis_type": analysis_type
        }
        return await self._make_request("POST", "/api/resume/analyze", data)
    
    async def generate_insights(self, resume_data: Dict[str, Any], target_role: str = None) -> Dict[str, Any]:
        """Generate career insights"""
        data = {
            "resume_data": resume_data,
            "target_role": target_role
        }
        return await self._make_request("POST", "/api/insights/generate", data)
    
    async def generate_cover_letter(
        self, 
        resume_data: Dict[str, Any], 
        job_description: str,
        company_name: str,
        position_title: str,
        tone: str = "professional"
    ) -> Dict[str, Any]:
        """Generate tailored cover letter"""
        data = {
            "resume_data": resume_data,
            "job_description": job_description,
            "company_name": company_name,
            "position_title": position_title,
            "tone": tone
        }
        return await self._make_request("POST", "/api/cover-letter/generate", data)
    
    async def search_jobs(
        self, 
        query: str, 
        location: str = None,
        experience_level: str = None,
        job_type: str = None,
        platforms: List[str] = None,
        max_results: int = 50
    ) -> Dict[str, Any]:
        """Search for jobs using AI agents"""
        data = {
            "query": query,
            "location": location,
            "experience_level": experience_level,
            "job_type": job_type,
            "platforms": platforms or ["linkedin", "indeed", "glassdoor"],
            "max_results": max_results
        }
        return await self._make_request("POST", "/api/jobs/search", data)
    
    async def auto_apply_job(
        self, 
        job_url: str,
        resume_data: Dict[str, Any],
        cover_letter: str,
        platform: str,
        credentials: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """Auto-apply to job using browser automation"""
        data = {
            "job_url": job_url,
            "resume_data": resume_data,
            "cover_letter": cover_letter,
            "platform": platform,
            "credentials": credentials
        }
        return await self._make_request("POST", "/api/apply/automate", data)
    
    async def chat_with_agent(self, message: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Chat with AI agent"""
        data = {
            "message": message,
            "context": context or {}
        }
        return await self._make_request("POST", "/api/chat/message", data)
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get detailed agent service status"""
        return await self._make_request("GET", "/api/status")
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

# Global agent client instance
agent_client = AgentClient()

# Convenience functions
async def get_agent_client() -> AgentClient:
    """Get agent client instance"""
    return agent_client

async def check_agent_health() -> bool:
    """Check if agent service is healthy"""
    try:
        await agent_client.health_check()
        return True
    except Exception as e:
        logger.error(f"Agent health check failed: {e}")
        return False

# Cleanup function
async def close_agent_client():
    """Close agent client connections"""
    await agent_client.close()

def get_agent_config():
    """Get agent configuration info (for debugging)"""
    return {
        "base_url": settings.agent_base_url,
        "timeout": settings.agent_timeout,
        "retry_attempts": settings.agent_retry_attempts,
        "api_key": "***" if settings.agent_api_key else None,
    } 