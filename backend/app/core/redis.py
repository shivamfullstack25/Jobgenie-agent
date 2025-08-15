"""
Redis Configuration and Connection Management
Uses environment variables for Redis configuration
"""

import redis
import asyncio
from typing import Optional
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class RedisManager:
    """Redis connection manager"""
    
    def __init__(self):
        self._redis_client: Optional[redis.Redis] = None
        self._async_redis_client: Optional[redis.asyncio.Redis] = None
    
    def get_redis_client(self) -> redis.Redis:
        """Get synchronous Redis client"""
        if self._redis_client is None:
            try:
                # Parse Redis URL and configure client
                self._redis_client = redis.from_url(
                    settings.redis_url,
                    password=settings.redis_password,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True,
                    health_check_interval=30,
                )
                
                # Test connection
                self._redis_client.ping()
                logger.info("Redis connection established successfully")
                
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                raise
        
        return self._redis_client
    
    async def get_async_redis_client(self) -> redis.asyncio.Redis:
        """Get asynchronous Redis client"""
        if self._async_redis_client is None:
            try:
                self._async_redis_client = redis.asyncio.from_url(
                    settings.redis_url,
                    password=settings.redis_password,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True,
                )
                
                # Test connection
                await self._async_redis_client.ping()
                logger.info("Async Redis connection established successfully")
                
            except Exception as e:
                logger.error(f"Failed to connect to async Redis: {e}")
                raise
        
        return self._async_redis_client
    
    def close_connections(self):
        """Close Redis connections"""
        if self._redis_client:
            self._redis_client.close()
            self._redis_client = None
        
        if self._async_redis_client:
            asyncio.create_task(self._async_redis_client.close())
            self._async_redis_client = None
    
    def check_connection(self) -> bool:
        """Check Redis connectivity"""
        try:
            client = self.get_redis_client()
            client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False
    
    async def check_async_connection(self) -> bool:
        """Check async Redis connectivity"""
        try:
            client = await self.get_async_redis_client()
            await client.ping()
            return True
        except Exception as e:
            logger.error(f"Async Redis health check failed: {e}")
            return False

# Global Redis manager instance
redis_manager = RedisManager()

# Convenience functions
def get_redis() -> redis.Redis:
    """Get Redis client instance"""
    return redis_manager.get_redis_client()

async def get_async_redis() -> redis.asyncio.Redis:
    """Get async Redis client instance"""
    return await redis_manager.get_async_redis_client()

def close_redis_connections():
    """Close all Redis connections"""
    redis_manager.close_connections()

# Cache utilities
class CacheManager:
    """Redis-based cache manager"""
    
    def __init__(self):
        self.redis_client = get_redis()
    
    def set(self, key: str, value: str, expire: int = 3600) -> bool:
        """Set cache value with expiration"""
        try:
            return self.redis_client.setex(key, expire, value)
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    def get(self, key: str) -> Optional[str]:
        """Get cache value"""
        try:
            return self.redis_client.get(key)
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete cache key"""
        try:
            return bool(self.redis_client.delete(key))
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if cache key exists"""
        try:
            return bool(self.redis_client.exists(key))
        except Exception as e:
            logger.error(f"Cache exists error: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear cache keys matching pattern"""
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Cache clear pattern error: {e}")
            return 0

# Global cache manager
cache = CacheManager()

def get_redis_info():
    """Get Redis configuration info (for debugging)"""
    return {
        "url": settings.redis_url.replace(settings.redis_password or "", "***"),
        "broker_url": settings.celery_broker_url.replace(settings.redis_password or "", "***"),
        "result_backend": settings.celery_result_backend.replace(settings.redis_password or "", "***"),
    } 