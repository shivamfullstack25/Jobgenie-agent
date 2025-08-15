"""
Redis-based caching for job data.

Provides efficient caching for scraped job listings to reduce API calls
and improve response times.
"""

import json
import logging
from typing import List, Dict, Any, Optional
import redis.asyncio as redis
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Initialize Redis connection
_redis_client: Optional[redis.Redis] = None


class MockRedisClient:
    """Mock Redis client for development when Redis is unavailable."""
    
    async def ping(self):
        return True
    
    async def get(self, key: str):
        return None
    
    async def setex(self, key: str, seconds: int, value: str):
        return True
    
    async def delete(self, key: str):
        return True
    
    async def exists(self, key: str):
        return False


async def get_redis_client() -> redis.Redis:
    """Get or create Redis client instance."""
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = redis.from_url(
                settings.redis_url,
                password=settings.redis_password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=30,
            )
            # Test connection
            await _redis_client.ping()
            logger.info("Redis connection established successfully for job caching")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            # Return a mock client that does nothing for development
            _redis_client = MockRedisClient()
    
    return _redis_client


async def cache_jobs(platform: str, search_query: str, jobs: List[Dict[str, Any]], ttl: int = 3600) -> bool:
    """
    Cache job listings for a specific platform and search query.
    
    Args:
        platform: Job platform name (linkedin, indeed, etc.)
        search_query: Search query used
        jobs: List of job dictionaries
        ttl: Time to live in seconds (default 1 hour)
        
    Returns:
        True if caching was successful
    """
    try:
        redis_client = await get_redis_client()
        cache_key = f"jobs:{platform}:{hash(search_query)}"
        
        job_data = {
            "platform": platform,
            "query": search_query,
            "jobs": jobs,
            "cached_at": datetime.utcnow().isoformat(),
            "count": len(jobs)
        }
        
        await redis_client.setex(
            cache_key,
            ttl,
            json.dumps(job_data)
        )
        
        logger.info(f"Cached {len(jobs)} jobs for {platform} with query: {search_query}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to cache jobs: {e}")
        return False


async def get_cached_jobs(platform: str, search_query: str) -> Optional[List[Dict[str, Any]]]:
    """
    Retrieve cached job listings.
    
    Args:
        platform: Job platform name
        search_query: Search query used
        
    Returns:
        List of cached jobs or None if not found/expired
    """
    try:
        redis_client = await get_redis_client()
        cache_key = f"jobs:{platform}:{hash(search_query)}"
        
        cached_data = await redis_client.get(cache_key)
        if cached_data:
            job_data = json.loads(cached_data)
            logger.info(f"Retrieved {job_data['count']} cached jobs for {platform}")
            return job_data["jobs"]
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to retrieve cached jobs: {e}")
        return None


async def cache_job_details(job_id: str, job_details: Dict[str, Any], ttl: int = 7200) -> bool:
    """
    Cache detailed job information.
    
    Args:
        job_id: Unique job identifier
        job_details: Detailed job information
        ttl: Time to live in seconds (default 2 hours)
        
    Returns:
        True if caching was successful
    """
    try:
        redis_client = await get_redis_client()
        cache_key = f"job_details:{job_id}"
        
        await redis_client.setex(
            cache_key,
            ttl,
            json.dumps(job_details)
        )
        
        logger.debug(f"Cached job details for job ID: {job_id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to cache job details: {e}")
        return False


async def get_cached_job_details(job_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve cached job details.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        Job details dictionary or None if not found
    """
    try:
        redis_client = await get_redis_client()
        cache_key = f"job_details:{job_id}"
        
        cached_data = await redis_client.get(cache_key)
        if cached_data:
            return json.loads(cached_data)
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to retrieve cached job details: {e}")
        return None


async def invalidate_cache(pattern: str) -> int:
    """
    Invalidate cache entries matching a pattern.
    
    Args:
        pattern: Redis pattern to match keys
        
    Returns:
        Number of keys deleted
    """
    try:
        redis_client = await get_redis_client()
        
        # Note: This is a simple implementation
        # In production, consider using SCAN for large datasets
        keys = []
        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            deleted = await redis_client.delete(*keys)
            logger.info(f"Invalidated {deleted} cache entries matching pattern: {pattern}")
            return deleted
        
        return 0
        
    except Exception as e:
        logger.error(f"Failed to invalidate cache: {e}")
        return 0


async def get_cache_stats() -> Dict[str, Any]:
    """
    Get cache statistics.
    
    Returns:
        Dictionary with cache statistics
    """
    try:
        redis_client = await get_redis_client()
        
        # Get basic Redis info
        info = await redis_client.info()
        
        # Count job-related keys
        job_keys = 0
        detail_keys = 0
        
        async for key in redis_client.scan_iter(match="jobs:*"):
            job_keys += 1
            
        async for key in redis_client.scan_iter(match="job_details:*"):
            detail_keys += 1
        
        return {
            "redis_version": info.get("redis_version"),
            "connected_clients": info.get("connected_clients"),
            "used_memory_human": info.get("used_memory_human"),
            "job_cache_keys": job_keys,
            "job_detail_keys": detail_keys,
            "total_keys": job_keys + detail_keys,
        }
        
    except Exception as e:
        logger.error(f"Failed to get cache stats: {e}")
        return {"error": str(e)}


# Import datetime here to avoid circular imports
from datetime import datetime 