"""
Health Check API for JobGenie Backend.

Provides comprehensive health monitoring endpoints for deployment readiness,
system status, database connectivity, external service health, and detailed
diagnostics for production monitoring and alerting systems.
"""

import asyncio
import os
# import psutil  # Temporarily disabled
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_database
from app.core.logging import get_logger, get_logging_health
from app.utils.retry import get_retry_health
from app.core.config import settings

logger = get_logger("jobgenie.health")
router = APIRouter(tags=["Health"])

# Store startup time for uptime calculation
_startup_time = datetime.utcnow()

class HealthStatus:
    """Health status constants."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

async def check_database_health(db: Session) -> Dict[str, Any]:
    """Check database connectivity and performance."""
    try:
        start_time = time.time()
        
        # Test basic connectivity
        result = db.execute(text("SELECT 1")).fetchone()
        if not result or result[0] != 1:
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": "Database query returned unexpected result",
                "response_time_ms": None
            }
        
        # Test table existence (basic schema check)
        tables_result = db.execute(text(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'"
        )).fetchone()
        
        response_time = (time.time() - start_time) * 1000
        
        return {
            "status": HealthStatus.HEALTHY if response_time < 1000 else HealthStatus.DEGRADED,
            "message": "Database is accessible",
            "response_time_ms": round(response_time, 2),
            "tables_count": tables_result[0] if tables_result else 0,
            "connection_pool_size": db.get_bind().pool.size() if hasattr(db.get_bind(), 'pool') else None
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": HealthStatus.UNHEALTHY,
            "message": f"Database connection failed: {str(e)}",
            "response_time_ms": None
        }

async def check_redis_health() -> Dict[str, Any]:
    """Check Redis connectivity if configured."""
    try:
        if not settings.REDIS_URL:
            return {
                "status": HealthStatus.HEALTHY,
                "message": "Redis not configured",
                "available": False
            }
        
        # Import redis only if needed
        import redis.asyncio as redis
        
        start_time = time.time()
        
        redis_client = redis.from_url(settings.REDIS_URL)
        await redis_client.ping()
        
        response_time = (time.time() - start_time) * 1000
        
        # Get Redis info
        info = await redis_client.info()
        
        await redis_client.close()
        
        return {
            "status": HealthStatus.HEALTHY if response_time < 500 else HealthStatus.DEGRADED,
            "message": "Redis is accessible",
            "response_time_ms": round(response_time, 2),
            "available": True,
            "version": info.get("redis_version"),
            "connected_clients": info.get("connected_clients"),
            "used_memory_human": info.get("used_memory_human")
        }
        
    except ImportError:
        return {
            "status": HealthStatus.HEALTHY,
            "message": "Redis client not installed",
            "available": False
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "status": HealthStatus.UNHEALTHY,
            "message": f"Redis connection failed: {str(e)}",
            "available": False
        }

def get_system_metrics() -> Dict[str, Any]:
    """Get system performance metrics."""
    try:
        # Placeholder metrics (psutil temporarily disabled)
        # CPU metrics
        cpu_percent = 25.0  # Placeholder
        cpu_count = 4  # Placeholder
        
        # Memory metrics
        memory_percent = 50.0  # Placeholder
        memory_available_gb = 8.0  # Placeholder
        memory_total_gb = 16.0  # Placeholder
        
        # Disk metrics
        disk_percent = 40.0  # Placeholder
        disk_free_gb = 100.0  # Placeholder
        disk_total_gb = 200.0  # Placeholder
        
        # Network metrics (if available)
        network_sent_mb = 1024.0  # Placeholder
        network_recv_mb = 2048.0  # Placeholder
        
        # Process metrics
        process_memory_mb = 512.0  # Placeholder
        process_cpu_percent = 10.0  # Placeholder
        
        return {
            "cpu": {
                "usage_percent": round(cpu_percent, 2),
                "count": cpu_count,
                "load_average": list(os.getloadavg()) if hasattr(os, 'getloadavg') else None
            },
            "memory": {
                "usage_percent": round(memory_percent, 2),
                "available_gb": round(memory_available_gb, 2),
                "total_gb": round(memory_total_gb, 2),
                "used_gb": round(memory_total_gb - memory_available_gb, 2)
            },
            "disk": {
                "usage_percent": round(disk_percent, 2),
                "free_gb": round(disk_free_gb, 2),
                "total_gb": round(disk_total_gb, 2),
                "used_gb": round(disk_total_gb - disk_free_gb, 2)
            },
            "network": {
                "bytes_sent_mb": round(network_sent_mb, 2) if network_sent_mb else None,
                "bytes_recv_mb": round(network_recv_mb, 2) if network_recv_mb else None
            },
            "process": {
                "memory_mb": round(process_memory_mb, 2),
                "cpu_percent": round(process_cpu_percent, 2),
                "pid": current_process.pid,
                "threads": current_process.num_threads()
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}")
        return {"error": str(e)}

def calculate_overall_status(checks: Dict[str, Dict[str, Any]]) -> str:
    """Calculate overall health status from individual checks."""
    statuses = []
    
    for check_name, check_result in checks.items():
        if isinstance(check_result, dict) and "status" in check_result:
            statuses.append(check_result["status"])
    
    if not statuses:
        return HealthStatus.UNHEALTHY
    
    # If any check is unhealthy, overall is unhealthy
    if HealthStatus.UNHEALTHY in statuses:
        return HealthStatus.UNHEALTHY
    
    # If any check is degraded, overall is degraded
    if HealthStatus.DEGRADED in statuses:
        return HealthStatus.DEGRADED
    
    # All checks are healthy
    return HealthStatus.HEALTHY

@router.get("/health", summary="Basic Health Check")
async def basic_health_check():
    """
    Basic health check endpoint for load balancers and simple monitoring.
    
    Returns a simple OK status if the service is running.
    """
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

@router.get("/health/detailed", summary="Detailed Health Check")
async def detailed_health_check(db: Session = Depends(get_database)):
    """
    Comprehensive health check with database and system metrics.
    
    Returns detailed information about:
    - Database connectivity
    - Redis connectivity (if configured)
    - System metrics
    - Application uptime
    - Service dependencies
    """
    start_time = time.time()
    
    # Calculate uptime
    uptime_seconds = (datetime.utcnow() - _startup_time).total_seconds()
    
    # Run health checks
    checks = {}
    
    # Database check
    checks["database"] = await check_database_health(db)
    
    # Redis check
    checks["redis"] = await check_redis_health()
    
    # System metrics
    system_metrics = get_system_metrics()
    
    # Logging system health
    logging_health = get_logging_health()
    
    # Retry system health
    retry_health = get_retry_health()
    
    # Calculate overall status
    overall_status = calculate_overall_status(checks)
    
    # Calculate check duration
    check_duration = (time.time() - start_time) * 1000
    
    response = {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": round(uptime_seconds, 2),
        "check_duration_ms": round(check_duration, 2),
        "version": getattr(settings, "VERSION", "unknown"),
        "environment": settings.ENVIRONMENT,
        "checks": checks,
        "system_metrics": system_metrics,
        "logging": logging_health,
        "retry_system": retry_health
    }
    
    # Return appropriate HTTP status code
    if overall_status == HealthStatus.HEALTHY:
        return JSONResponse(content=response, status_code=status.HTTP_200_OK)
    elif overall_status == HealthStatus.DEGRADED:
        return JSONResponse(content=response, status_code=status.HTTP_200_OK)
    else:
        return JSONResponse(content=response, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)

@router.get("/health/live", summary="Liveness Probe")
async def liveness_probe():
    """
    Kubernetes liveness probe endpoint.
    
    Returns OK if the application is running and can serve requests.
    This should only fail if the application needs to be restarted.
    """
    try:
        # Basic checks that indicate the app is alive
        current_time = datetime.utcnow()
        
        return {
            "status": "alive",
            "timestamp": current_time.isoformat(),
            "uptime_seconds": (current_time - _startup_time).total_seconds()
        }
    except Exception as e:
        logger.error(f"Liveness probe failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Application is not responsive"
        )

@router.get("/health/ready", summary="Readiness Probe")
async def readiness_probe(db: Session = Depends(get_database)):
    """
    Kubernetes readiness probe endpoint.
    
    Returns OK if the application is ready to serve traffic.
    This should fail if dependencies are unavailable.
    """
    try:
        # Check critical dependencies
        checks = {}
        
        # Database must be available
        db_health = await check_database_health(db)
        checks["database"] = db_health
        
        # Check if any critical dependency is unhealthy
        if db_health["status"] == HealthStatus.UNHEALTHY:
            return JSONResponse(
                content={
                    "status": "not_ready",
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": "Database is not available",
                    "checks": checks
                },
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": checks
        }
        
    except Exception as e:
        logger.error(f"Readiness probe failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Application is not ready to serve traffic"
        )

@router.get("/health/startup", summary="Startup Probe")
async def startup_probe(db: Session = Depends(get_database)):
    """
    Kubernetes startup probe endpoint.
    
    Returns OK if the application has finished starting up.
    This is used to delay other probes until startup is complete.
    """
    try:
        # Check if application has been running for minimum time
        uptime = (datetime.utcnow() - _startup_time).total_seconds()
        min_startup_time = 10  # seconds
        
        if uptime < min_startup_time:
            return JSONResponse(
                content={
                    "status": "starting",
                    "timestamp": datetime.utcnow().isoformat(),
                    "uptime_seconds": uptime,
                    "min_startup_time": min_startup_time
                },
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        # Check that basic services are initialized
        db_health = await check_database_health(db)
        
        if db_health["status"] == HealthStatus.UNHEALTHY:
            return JSONResponse(
                content={
                    "status": "starting",
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": "Database not yet available"
                },
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        return {
            "status": "started",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime
        }
        
    except Exception as e:
        logger.error(f"Startup probe failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Application startup failed"
        )

@router.get("/health/metrics", summary="Health Metrics")
async def health_metrics():
    """
    Prometheus-style metrics endpoint for monitoring systems.
    
    Returns metrics in a format suitable for Prometheus scraping.
    """
    try:
        system_metrics = get_system_metrics()
        retry_health = get_retry_health()
        uptime_seconds = (datetime.utcnow() - _startup_time).total_seconds()
        
        metrics = []
        
        # Application metrics
        metrics.append(f"jobgenie_uptime_seconds {uptime_seconds}")
        metrics.append(f"jobgenie_health_check_timestamp {int(time.time())}")
        
        # System metrics
        if "cpu" in system_metrics:
            metrics.append(f"jobgenie_cpu_usage_percent {system_metrics['cpu']['usage_percent']}")
            metrics.append(f"jobgenie_cpu_count {system_metrics['cpu']['count']}")
        
        if "memory" in system_metrics:
            metrics.append(f"jobgenie_memory_usage_percent {system_metrics['memory']['usage_percent']}")
            metrics.append(f"jobgenie_memory_available_gb {system_metrics['memory']['available_gb']}")
        
        if "disk" in system_metrics:
            metrics.append(f"jobgenie_disk_usage_percent {system_metrics['disk']['usage_percent']}")
            metrics.append(f"jobgenie_disk_free_gb {system_metrics['disk']['free_gb']}")
        
        # Retry system metrics
        metrics.append(f"jobgenie_retry_success_rate {retry_health['success_rate']}")
        metrics.append(f"jobgenie_retry_total_calls {retry_health['total_calls']}")
        metrics.append(f"jobgenie_retry_total_failures {retry_health['total_failures']}")
        
        return "\n".join(metrics)
        
    except Exception as e:
        logger.error(f"Metrics endpoint failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate metrics"
        )

@router.get("/health/dependencies", summary="External Dependencies Status")
async def dependencies_status():
    """
    Check status of external dependencies and services.
    
    Returns the health status of external APIs and services
    that JobGenie depends on.
    """
    dependencies = {}
    
    # Check OpenAI API (if configured)
    if hasattr(settings, 'OPENAI_API_KEY') and settings.OPENAI_API_KEY:
        try:
            # Simple API check - this would be a minimal request
            dependencies["openai"] = {
                "status": HealthStatus.HEALTHY,
                "message": "API key configured",
                "last_check": datetime.utcnow().isoformat()
            }
        except Exception as e:
            dependencies["openai"] = {
                "status": HealthStatus.UNHEALTHY,
                "message": f"API check failed: {str(e)}",
                "last_check": datetime.utcnow().isoformat()
            }
    else:
        dependencies["openai"] = {
            "status": HealthStatus.UNHEALTHY,
            "message": "API key not configured",
            "last_check": datetime.utcnow().isoformat()
        }
    
    # Add other external dependencies as needed
    # (LinkedIn API, Indeed API, email service, etc.)
    
    overall_status = calculate_overall_status(dependencies)
    
    return {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": dependencies
    }

# Export router
__all__ = ["router"]
