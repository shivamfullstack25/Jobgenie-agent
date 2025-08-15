"""
Celery Configuration for JobGenie Scheduler Agent.

This module configures Celery for distributed task processing including:
- Redis broker for message queuing
- Beat scheduler for periodic tasks
- Task routing and serialization
- Monitoring and logging
- Auto-scaling worker configuration
"""

import logging
import os
from datetime import timedelta, datetime
from typing import Dict, Any

from celery import Celery
from celery.schedules import crontab
from kombu import Queue

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Celery application configuration
def create_celery_app() -> Celery:
    """Create and configure Celery application."""
    
    celery_app = Celery(
        "jobgenie",
        broker=settings.celery_broker_url,
        backend=settings.celery_result_backend,
        include=[
            "app.tasks.scheduler",
            "app.tasks.job_fetching",
            "app.tasks.auto_apply",
            "app.tasks.notifications",
            "app.tasks.analytics"
        ]
    )
    
    # Celery configuration
    celery_config = {
        # Basic settings
        'timezone': 'UTC',
        'enable_utc': True,
        
        # Broker settings
        'broker_url': settings.celery_broker_url,
        'result_backend': settings.celery_result_backend,
        'broker_connection_retry_on_startup': True,
        'broker_connection_retry': True,
        
        # Task settings
        'task_serializer': 'json',
        'accept_content': ['json'],
        'result_serializer': 'json',
        'task_time_limit': 300,  # 5 minutes
        'task_soft_time_limit': 240,  # 4 minutes
        'task_acks_late': True,
        'worker_prefetch_multiplier': 1,
        
        # Result settings
        'result_expires': 3600,  # 1 hour
        'result_persistent': True,
        
        # Security
        'worker_disable_rate_limits': False,
        'task_reject_on_worker_lost': True,
        
        # Monitoring
        'worker_send_task_events': True,
        'task_send_sent_event': True,
        
        # Queue routing
        'task_routes': {
            'app.tasks.scheduler.*': {'queue': 'scheduler'},
            'app.tasks.job_fetching.*': {'queue': 'jobs'},
            'app.tasks.auto_apply.*': {'queue': 'applications'},
            'app.tasks.notifications.*': {'queue': 'notifications'},
            'app.tasks.analytics.*': {'queue': 'analytics'},
        },
        
        # Queues
        'task_default_queue': 'default',
        'task_queues': [
            Queue('default', routing_key='default'),
            Queue('scheduler', routing_key='scheduler'),
            Queue('jobs', routing_key='jobs'),
            Queue('applications', routing_key='applications'),
            Queue('notifications', routing_key='notifications'),
            Queue('analytics', routing_key='analytics'),
        ],
        
        # Beat schedule for periodic tasks
        'beat_schedule': {
            # Daily job search at 6 AM UTC
            'daily-job-search': {
                'task': 'app.tasks.scheduler.run_daily_job_search',
                'schedule': crontab(hour=6, minute=0),
                'options': {'queue': 'scheduler'}
            },
            
            # Check for new jobs every 4 hours
            'check-new-jobs': {
                'task': 'app.tasks.job_fetching.check_new_jobs',
                'schedule': crontab(minute=0, hour='*/4'),
                'options': {'queue': 'jobs'}
            },
            
            # Send daily digest at 8 AM local time
            'daily-digest': {
                'task': 'app.tasks.notifications.send_daily_digest',
                'schedule': crontab(hour=8, minute=0),
                'options': {'queue': 'notifications'}
            },
            
            # Clean up old data weekly
            'weekly-cleanup': {
                'task': 'app.tasks.analytics.cleanup_old_data',
                'schedule': crontab(hour=2, minute=0, day_of_week=0),
                'options': {'queue': 'analytics'}
            },
            
            # Health check every 5 minutes
            'health-check': {
                'task': 'app.tasks.scheduler.health_check',
                'schedule': timedelta(minutes=5),
                'options': {'queue': 'default'}
            },
        },
    }
    
    # Apply configuration
    celery_app.config_from_object(celery_config)
    
    logger.info(f"Celery app configured with broker: {settings.celery_broker_url}")
    return celery_app

# Create global celery instance
celery_app = create_celery_app()

# Task decorator for easier task creation
def task(*args, **kwargs):
    """Decorator for creating Celery tasks."""
    return celery_app.task(*args, **kwargs)

# Health check utilities
@celery_app.task(bind=True)
def health_check(self):
    """Basic health check task."""
    return {
        'status': 'healthy',
        'worker_id': self.request.id,
        'timestamp': str(datetime.utcnow()),
        'broker': settings.celery_broker_url,
        'backend': settings.celery_result_backend,
    }

class SchedulerConfig:
    """Configuration for scheduler-specific settings."""
    
    # Default scheduling intervals
    DEFAULT_DAILY_HOUR = 6  # 6 AM UTC
    DEFAULT_WEEKLY_DAY = 0  # Sunday
    
    # Rate limiting
    MAX_JOBS_PER_USER_DAILY = 50
    MAX_APPLICATIONS_PER_USER_DAILY = 25
    
    # Retry configuration
    TASK_RETRY_DELAY = 60  # seconds
    TASK_MAX_RETRIES = 3
    
    # Session management
    SESSION_TIMEOUT_HOURS = 2
    OLD_SESSION_CLEANUP_DAYS = 30
    
    # Job fetching limits
    MAX_JOBS_TO_FETCH = 100
    JOB_SEARCH_TIMEOUT = 300  # 5 minutes
    
    @classmethod
    def get_user_schedule(cls, user_preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Get personalized schedule based on user preferences."""
        schedule_hour = user_preferences.get("preferred_search_hour", cls.DEFAULT_DAILY_HOUR)
        schedule_days = user_preferences.get("search_days", [0, 1, 2, 3, 4])  # Weekdays by default
        
        return {
            "hour": schedule_hour,
            "days": schedule_days,
            "enabled": user_preferences.get("auto_scheduler_enabled", False),
            "max_applications": user_preferences.get("max_daily_applications", cls.MAX_APPLICATIONS_PER_USER_DAILY)
        }

def add_user_to_scheduler(user_id: str, preferences: Dict[str, Any]) -> bool:
    """Add a user to the scheduler with personalized timing."""
    try:
        schedule_config = SchedulerConfig.get_user_schedule(preferences)
        
        if not schedule_config["enabled"]:
            return False
        
        # Create personalized schedule
        task_name = f"user-{user_id}-daily-search"
        
        # Convert days list to crontab format
        days_of_week = ",".join(map(str, schedule_config["days"]))
        
        celery_app.conf.beat_schedule[task_name] = {
            "task": "app.tasks.scheduler.run_user_job_search",
            "schedule": crontab(
                hour=schedule_config["hour"],
                minute=0,
                day_of_week=days_of_week
            ),
            "args": (user_id,),
            "kwargs": {
                "max_applications": schedule_config["max_applications"]
            }
        }
        
        logger.info(f"Added user {user_id} to scheduler: {schedule_config}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to add user {user_id} to scheduler: {e}")
        return False

def remove_user_from_scheduler(user_id: str) -> bool:
    """Remove a user from the scheduler."""
    try:
        task_name = f"user-{user_id}-daily-search"
        
        if task_name in celery_app.conf.beat_schedule:
            del celery_app.conf.beat_schedule[task_name]
            logger.info(f"Removed user {user_id} from scheduler")
            return True
        else:
            logger.warning(f"User {user_id} not found in scheduler")
            return False
            
    except Exception as e:
        logger.error(f"Failed to remove user {user_id} from scheduler: {e}")
        return False

def update_user_schedule(user_id: str, preferences: Dict[str, Any]) -> bool:
    """Update a user's schedule with new preferences."""
    try:
        # Remove existing schedule
        remove_user_from_scheduler(user_id)
        
        # Add with new preferences
        return add_user_to_scheduler(user_id, preferences)
        
    except Exception as e:
        logger.error(f"Failed to update schedule for user {user_id}: {e}")
        return False

def get_active_schedulers() -> Dict[str, Dict[str, Any]]:
    """Get all active user schedulers."""
    try:
        active_schedulers = {}
        
        for task_name, task_config in celery_app.conf.beat_schedule.items():
            if task_name.startswith("user-") and task_name.endswith("-daily-search"):
                user_id = task_name.replace("user-", "").replace("-daily-search", "")
                active_schedulers[user_id] = {
                    "schedule": task_config["schedule"],
                    "max_applications": task_config.get("kwargs", {}).get("max_applications", 25),
                    "next_run": None  # Would need to query Celery beat for this
                }
        
        return active_schedulers
        
    except Exception as e:
        logger.error(f"Failed to get active schedulers: {e}")
        return {}

def get_scheduler_stats() -> Dict[str, Any]:
    """Get overall scheduler statistics."""
    try:
        active_schedulers = get_active_schedulers()
        
        return {
            "total_users": len(active_schedulers),
            "total_scheduled_tasks": len(celery_app.conf.beat_schedule),
            "active_user_schedulers": len(active_schedulers),
            "system_tasks": len(celery_app.conf.beat_schedule) - len(active_schedulers),
            "scheduler_status": "running" if celery_app.control.inspect().active() else "stopped"
        }
        
    except Exception as e:
        logger.error(f"Failed to get scheduler stats: {e}")
        return {
            "total_users": 0,
            "total_scheduled_tasks": 0,
            "active_user_schedulers": 0,
            "system_tasks": 0,
            "scheduler_status": "error"
        }

# Task registration helpers
def register_task(name: str):
    """Decorator to register tasks with Celery."""
    def decorator(func):
        return celery_app.task(name=name, bind=True)(func)
    return decorator

# Error handling for tasks
class TaskError(Exception):
    """Custom exception for task errors."""
    pass

class SchedulerError(TaskError):
    """Custom exception for scheduler-related errors."""
    pass

class JobFetchingError(TaskError):
    """Custom exception for job fetching errors."""
    pass

class AutoApplyError(TaskError):
    """Custom exception for auto-apply errors."""
    pass

# Utility functions for task management
def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get status of a specific task."""
    try:
        result = celery_app.AsyncResult(task_id)
        return {
            "task_id": task_id,
            "status": result.status,
            "result": result.result if result.ready() else None,
            "traceback": result.traceback if result.failed() else None,
            "date_done": result.date_done.isoformat() if result.date_done else None
        }
    except Exception as e:
        return {
            "task_id": task_id,
            "status": "ERROR",
            "result": None,
            "traceback": str(e),
            "date_done": None
        }

def cancel_task(task_id: str) -> bool:
    """Cancel a running task."""
    try:
        celery_app.control.revoke(task_id, terminate=True)
        return True
    except Exception as e:
        logger.error(f"Failed to cancel task {task_id}: {e}")
        return False

def get_worker_stats() -> Dict[str, Any]:
    """Get Celery worker statistics."""
    try:
        inspect = celery_app.control.inspect()
        
        return {
            "active": inspect.active(),
            "scheduled": inspect.scheduled(),
            "reserved": inspect.reserved(),
            "stats": inspect.stats(),
            "registered": inspect.registered()
        }
    except Exception as e:
        logger.error(f"Failed to get worker stats: {e}")
        return {}

# Export main components
__all__ = [
    "celery_app",
    "SchedulerConfig",
    "add_user_to_scheduler",
    "remove_user_from_scheduler",
    "update_user_schedule",
    "get_active_schedulers",
    "get_scheduler_stats",
    "register_task",
    "TaskError",
    "SchedulerError",
    "JobFetchingError",
    "AutoApplyError",
    "get_task_status",
    "cancel_task",
    "get_worker_stats"
] 