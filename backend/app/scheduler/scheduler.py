import asyncio
from datetime import datetime
from typing import Dict, List

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

from app.agents.auto_apply_agent import auto_apply_multiple_jobs
from app.services.notifications.email_service import send_daily_summary_email

# Global scheduler instance
scheduler = AsyncIOScheduler()


async def scheduled_auto_apply(job_urls: List[str], user_credentials: dict):
    """
    Scheduled job to auto-apply to multiple jobs.
    
    Args:
        job_urls: List of job URLs to apply to
        user_credentials: User login credentials
    """
    try:
        logger.info(f"Starting scheduled auto-apply for {len(job_urls)} jobs")
        
        result = await auto_apply_multiple_jobs(job_urls, user_credentials)
        
        logger.info(f"Scheduled auto-apply completed: {result['success_count']} successful, {result['failure_count']} failed")
        
        # Send summary email if there were applications
        if result['success_count'] > 0:
            await send_daily_summary_email(
                user_credentials["email"],
                result['applied'],
                result['success_count']
            )
            
    except Exception as e:
        logger.error(f"Error in scheduled auto-apply: {str(e)}")


def schedule_auto_apply_jobs(
    job_urls: List[str], 
    user_credentials: dict,
    schedule_time: str = "09:00",
    timezone: str = "UTC"
):
    """
    Schedule auto-apply for jobs at a specific time daily.
    
    Args:
        job_urls: List of job URLs to apply to
        user_credentials: User login credentials
        schedule_time: Time to run in HH:MM format (default: 09:00)
        timezone: Timezone for scheduling (default: UTC)
    """
    try:
        # Parse schedule time
        hour, minute = map(int, schedule_time.split(':'))
        
        # Create unique job ID
        job_id = f"auto_apply_{user_credentials['email']}_{datetime.now().timestamp()}"
        
        # Add job to scheduler
        scheduler.add_job(
            scheduled_auto_apply,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=timezone),
            args=[job_urls, user_credentials],
            id=job_id,
            replace_existing=True
        )
        
        logger.info(f"Scheduled auto-apply job {job_id} for {schedule_time} {timezone}")
        return job_id
        
    except Exception as e:
        logger.error(f"Error scheduling auto-apply jobs: {str(e)}")
        return None


def schedule_daily_summary(user_email: str, schedule_time: str = "18:00", timezone: str = "UTC"):
    """
    Schedule daily summary email.
    
    Args:
        user_email: Email address to send summary to
        schedule_time: Time to send summary in HH:MM format
        timezone: Timezone for scheduling
    """
    try:
        hour, minute = map(int, schedule_time.split(':'))
        job_id = f"daily_summary_{user_email}"
        
        async def send_summary():
            # This would typically fetch data from database
            # For now, we'll send a basic summary
            await send_daily_summary_email(user_email, [], 0)
        
        scheduler.add_job(
            send_summary,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=timezone),
            id=job_id,
            replace_existing=True
        )
        
        logger.info(f"Scheduled daily summary for {user_email} at {schedule_time} {timezone}")
        return job_id
        
    except Exception as e:
        logger.error(f"Error scheduling daily summary: {str(e)}")
        return None


def schedule_weekly_job_check(
    user_credentials: dict,
    preferences: dict,
    schedule_time: str = "10:00",
    day_of_week: int = 1,  # Monday
    timezone: str = "UTC"
):
    """
    Schedule weekly job matching and auto-application.
    
    Args:
        user_credentials: User login credentials
        preferences: Job search preferences
        schedule_time: Time to run check
        day_of_week: Day of week (0=Monday, 6=Sunday)
        timezone: Timezone for scheduling
    """
    try:
        hour, minute = map(int, schedule_time.split(':'))
        job_id = f"weekly_check_{user_credentials['email']}"
        
        async def weekly_job_check():
            # This would typically:
            # 1. Get user's resume
            # 2. Find new job matches
            # 3. Auto-apply to top matches
            # For now, just log the activity
            logger.info(f"Weekly job check for {user_credentials['email']}")
        
        scheduler.add_job(
            weekly_job_check,
            trigger=CronTrigger(
                hour=hour, 
                minute=minute, 
                day_of_week=day_of_week,
                timezone=timezone
            ),
            id=job_id,
            replace_existing=True
        )
        
        logger.info(f"Scheduled weekly job check for {user_credentials['email']}")
        return job_id
        
    except Exception as e:
        logger.error(f"Error scheduling weekly job check: {str(e)}")
        return None


def start_scheduler():
    """Start the scheduler."""
    try:
        if not scheduler.running:
            scheduler.start()
            logger.info("Job scheduler started successfully")
        else:
            logger.info("Scheduler is already running")
    except Exception as e:
        logger.error(f"Error starting scheduler: {str(e)}")


def stop_scheduler():
    """Stop the scheduler."""
    try:
        if scheduler.running:
            scheduler.shutdown(wait=False)
            logger.info("Job scheduler stopped")
        else:
            logger.info("Scheduler is not running")
    except Exception as e:
        logger.error(f"Error stopping scheduler: {str(e)}")


def list_scheduled_jobs() -> List[Dict]:
    """
    List all currently scheduled jobs.
    
    Returns:
        List of job information dictionaries
    """
    try:
        jobs = []
        for job in scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name or "Unnamed Job",
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
        return jobs
    except Exception as e:
        logger.error(f"Error listing scheduled jobs: {str(e)}")
        return []


def remove_scheduled_job(job_id: str) -> bool:
    """
    Remove a scheduled job.
    
    Args:
        job_id: ID of the job to remove
        
    Returns:
        True if job was removed, False otherwise
    """
    try:
        scheduler.remove_job(job_id)
        logger.info(f"Removed scheduled job: {job_id}")
        return True
    except Exception as e:
        logger.error(f"Error removing job {job_id}: {str(e)}")
        return False


async def main():
    """Main function to run the scheduler."""
    logger.info("Starting JobGenie Scheduler")
    
    # Start the scheduler
    start_scheduler()
    
    try:
        # Keep the scheduler running
        while True:
            await asyncio.sleep(60)  # Check every minute
            
            # Log scheduler status periodically
            if scheduler.running:
                jobs_count = len(scheduler.get_jobs())
                logger.debug(f"Scheduler running with {jobs_count} jobs")
            
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        stop_scheduler()
        logger.info("Scheduler shutdown complete")


if __name__ == "__main__":
    asyncio.run(main()) 