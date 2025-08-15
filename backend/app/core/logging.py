"""
Enhanced Logging Utilities for JobGenie Backend.

Provides structured logging with user action tracking,
performance monitoring, and audit trails.
"""

import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime


def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


def log_user_action(
    action: str,
    user_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log a user action with structured data.
    
    Args:
        action: Action name/type
        user_id: ID of the user performing the action
        **kwargs: Additional action data
    """
    logger = get_logger("user_actions")
    
    log_data = {
        "action": action,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    logger.info(f"User Action: {json.dumps(log_data)}")


def log_api_request(
    method: str,
    path: str,
    user_id: Optional[str] = None,
    status_code: Optional[int] = None,
    duration_ms: Optional[float] = None,
    **kwargs
) -> None:
    """
    Log an API request with performance data.
    
    Args:
        method: HTTP method
        path: Request path
        user_id: ID of the user making the request
        status_code: HTTP response status code
        duration_ms: Request duration in milliseconds
        **kwargs: Additional request data
    """
    logger = get_logger("api_requests")
    
    log_data = {
        "method": method,
        "path": path,
        "user_id": user_id,
        "status_code": status_code,
        "duration_ms": duration_ms,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    logger.info(f"API Request: {json.dumps(log_data)}")


def log_background_task(
    task_name: str,
    task_id: Optional[str] = None,
    user_id: Optional[str] = None,
    status: str = "started",
    **kwargs
) -> None:
    """
    Log a background task event.
    
    Args:
        task_name: Name of the background task
        task_id: Unique task identifier
        user_id: ID of the user associated with the task
        status: Task status (started, completed, failed, etc.)
        **kwargs: Additional task data
    """
    logger = get_logger("background_tasks")
    
    log_data = {
        "task_name": task_name,
        "task_id": task_id,
        "user_id": user_id,
        "status": status,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    logger.info(f"Background Task: {json.dumps(log_data)}")


def log_error(
    error: Exception,
    context: Optional[str] = None,
    user_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log an error with context information.
    
    Args:
        error: The exception that occurred
        context: Additional context about where the error occurred
        user_id: ID of the user associated with the error
        **kwargs: Additional error data
    """
    logger = get_logger("errors")
    
    log_data = {
        "error_type": type(error).__name__,
        "error_message": str(error),
        "context": context,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    logger.error(f"Error: {json.dumps(log_data)}", exc_info=True)


def log_performance_metric(
    metric_name: str,
    value: float,
    unit: str = "ms",
    user_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log a performance metric.
    
    Args:
        metric_name: Name of the metric
        value: Metric value
        unit: Unit of measurement
        user_id: ID of the user associated with the metric
        **kwargs: Additional metric data
    """
    logger = get_logger("performance")
    
    log_data = {
        "metric_name": metric_name,
        "value": value,
        "unit": unit,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    logger.info(f"Performance Metric: {json.dumps(log_data)}")


def get_logging_health() -> Dict[str, Any]:
    """
    Get logging system health status.
    
    Returns:
        Dictionary containing logging health information
    """
    try:
        # Test if we can create a logger and log a message
        test_logger = get_logger("health_check")
        test_logger.info("Logging health check")
        
        return {
            "status": "healthy",
            "available": True,
            "message": "Logging system is operational"
        }
    except Exception as e:
        return {
            "status": "unhealthy", 
            "available": False,
            "message": f"Logging system error: {str(e)}"
        }
