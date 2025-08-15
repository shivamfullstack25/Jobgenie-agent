"""
Redis Cache Management
Uses environment-based Redis configuration
"""

import redis.asyncio as redis
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)
_settings = get_settings()

# Create Redis client with environment configuration
_redis = redis.from_url(
    _settings.redis_url,
    password=_settings.redis_password,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    retry_on_timeout=True,
    health_check_interval=30,
)

async def cache_get(key: str) -> str | None:
    """Get value from cache."""
    try:
        return await _redis.get(key)
    except Exception as e:
        logger.warning(f"Cache get failed for key {key}: {e}")
        return None

async def cache_set(key: str, value: str, expire: int = 3600) -> bool:
    """Set value in cache with expiration."""
    try:
        return await _redis.setex(key, expire, value)
    except Exception as e:
        logger.warning(f"Cache set failed for key {key}: {e}")
        return False

async def cache_delete(key: str) -> bool:
    """Delete key from cache."""
    try:
        return bool(await _redis.delete(key))
    except Exception as e:
        logger.warning(f"Cache delete failed for key {key}: {e}")
        return False

async def cache_exists(key: str) -> bool:
    """Check if key exists in cache."""
    try:
        return bool(await _redis.exists(key))
    except Exception as e:
        logger.warning(f"Cache exists check failed for key {key}: {e}")
        return False

async def cache_health_check() -> bool:
    """Check Redis connection health."""
    try:
        await _redis.ping()
        return True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False 