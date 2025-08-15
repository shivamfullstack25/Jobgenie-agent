"""
Scheduler Tasks for JobGenie Autonomous AI Assistant.

This module implements distributed tasks for:
- Daily job search and auto-apply workflows
- User preference-based job matching
- Session management and cleanup
- Analytics and reporting
- Health monitoring and error recovery
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
from uuid import uuid4

from celery import Task
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.core.celery_worker import celery_app, SchedulerConfig, SchedulerError
from app.core.database import get_database
from app.core.logging import get_logger
from app.models.user import User
from app.models.jobs import JobApplication, ApplicationStatus
from app.agents.auto_apply_agent import auto_apply_to_jobs, AutoApplySession
from app.agents.job_fetching_agent import fetch_and_rank_jobs
from app.services.resume_service import get_user_resume_path, extract_resume_text
from app.services.cover_letter_generator import generate_cover_letter
from app.realtime.notifications import push_notification
from app.services.job_search import JobSearchService
from app.services.analytics import AnalyticsService

logger = get_logger(__name__)

class SchedulerTask(Task):
    """Base task class with enhanced error handling and logging."""
    
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': SchedulerConfig.TASK_MAX_RETRIES}
    retry_backoff = True
    retry_backoff_max = 600  # 10 minutes
    retry_jitter = True
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure."""
        logger.error(f"Task {task_id} failed: {exc}")
        logger.error(f"Exception info: {einfo}")
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Handle task retry."""
        logger.warning(f"Task {task_id} retrying: {exc}")
    
    def on_success(self, retval, task_id, args, kwargs):
        """Handle task success."""
        logger.info(f"Task {task_id} completed successfully")

@celery_app.task(base=SchedulerTask, name="app.tasks.scheduler.run_daily_job_search")
def run_daily_job_search():
    """
    Run daily job search for all users with auto-scheduler enabled.
    
    This is the main scheduler task that:
    1. Finds all users with auto-scheduler enabled
    2. Runs personalized job search for each user
    3. Applies to relevant jobs using CrewAI workflows
    4. Sends notifications and updates analytics
    """
    logger.info("Starting daily job search for all enabled users")
    
    try:
        db = next(get_database())
        
        # Get all users with auto-scheduler enabled
        users_with_scheduler = db.query(User).filter(
            and_(
                User.is_active == True,
                User.preferences.has_key("auto_scheduler_enabled"),  # type: ignore
                User.preferences["auto_scheduler_enabled"].astext.cast(bool) == True  # type: ignore
            )
        ).all()
        
        logger.info(f"Found {len(users_with_scheduler)} users with auto-scheduler enabled")
        
        total_processed = 0
        total_applications = 0
        total_errors = 0
        
        # Process each user
        for user in users_with_scheduler:
            try:
                # Run individual user job search
                result = run_user_job_search.delay(
                    str(user.id),
                    max_applications=user.preferences.get("max_daily_applications", 25)
                )
                
                total_processed += 1
                logger.info(f"Scheduled job search for user {user.id}: {result.id}")
                
            except Exception as e:
                total_errors += 1
                logger.error(f"Failed to schedule job search for user {user.id}: {e}")
                
                # Send error notification to user
                try:
                    asyncio.create_task(push_notification(str(user.id), {
                        "type": "scheduler_error",
                        "title": "Scheduler Error",
                        "message": "Failed to run your daily job search. Please check your settings.",
                        "error": str(e)
                    }))
                except Exception as notify_error:
                    logger.error(f"Failed to send error notification to user {user.id}: {notify_error}")
        
        # Update global analytics
        try:
            analytics = AnalyticsService()
            analytics.record_scheduler_run({
                "total_users": len(users_with_scheduler),
                "processed_users": total_processed,
                "errors": total_errors,
                "timestamp": datetime.utcnow()
            })
        except Exception as e:
            logger.error(f"Failed to update scheduler analytics: {e}")
        
        result = {
            "total_users": len(users_with_scheduler),
            "processed": total_processed,
            "errors": total_errors,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Daily job search completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Daily job search failed: {e}")
        raise SchedulerError(f"Daily job search failed: {e}")
    
    finally:
        db.close()

@celery_app.task(base=SchedulerTask, name="app.tasks.scheduler.run_user_job_search")
def run_user_job_search(user_id: str, max_applications: int = 25):
    """
    Run job search and auto-apply for a specific user.
    
    Args:
        user_id: User ID to run job search for
        max_applications: Maximum number of applications to submit
    """
    logger.info(f"Starting job search for user {user_id}")
    
    try:
        db = next(get_database())
        
        # Get user and validate
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise SchedulerError(f"User {user_id} not found")
        
        if not user.is_active:
            raise SchedulerError(f"User {user_id} is not active")
        
        preferences = user.preferences or {}
        if not preferences.get("auto_scheduler_enabled", False):
            logger.warning(f"Auto-scheduler not enabled for user {user_id}")
            return {"status": "skipped", "reason": "scheduler_disabled"}
        
        # Get user's resume
        resume_path = get_user_resume_path(user_id)
        if not resume_path:
            raise SchedulerError(f"No resume found for user {user_id}")
        
        resume_text = extract_resume_text(resume_path)
        if not resume_text:
            raise SchedulerError(f"Failed to extract resume text for user {user_id}")
        
        # Check daily application limit
        today = datetime.utcnow().date()
        daily_applications = db.query(func.count(JobApplication.id)).filter(
            and_(
                JobApplication.user_id == user_id,
                func.date(JobApplication.applied_at) == today,
                JobApplication.status == ApplicationStatus.APPLIED
            )
        ).scalar()
        
        if daily_applications >= max_applications:
            logger.info(f"User {user_id} has reached daily application limit ({daily_applications}/{max_applications})")
            return {
                "status": "limit_reached",
                "daily_applications": daily_applications,
                "limit": max_applications
            }
        
        remaining_applications = max_applications - daily_applications
        
        # Step 1: Fetch and rank jobs using CrewAI
        logger.info(f"Fetching jobs for user {user_id}")
        job_search_service = JobSearchService()
        
        search_params = {
            "keywords": preferences.get("job_keywords", []),
            "locations": preferences.get("preferred_locations", []),
            "job_types": preferences.get("preferred_job_types", []),
            "experience_levels": preferences.get("experience_levels", []),
            "salary_range": preferences.get("salary_range", {}),
            "remote_only": preferences.get("remote_only", False),
            "exclude_companies": preferences.get("excluded_companies", []),
            "max_results": min(remaining_applications * 3, 100)  # Fetch 3x more than needed for ranking
        }
        
        jobs = await job_search_service.search_jobs(search_params)
        
        if not jobs:
            logger.warning(f"No jobs found for user {user_id}")
            
            # Send notification
            await push_notification(user_id, {
                "type": "scheduler_no_jobs",
                "title": "No New Jobs Found",
                "message": "No new job opportunities were found matching your preferences today.",
                "suggestions": [
                    "Consider broadening your search criteria",
                    "Update your job keywords",
                    "Check your location preferences"
                ]
            })
            
            return {"status": "no_jobs", "search_params": search_params}
        
        # Step 2: Rank jobs using AI
        logger.info(f"Ranking {len(jobs)} jobs for user {user_id}")
        ranked_jobs = await fetch_and_rank_jobs(resume_text, preferences, jobs)
        
        # Take only the top jobs up to remaining application limit
        top_jobs = ranked_jobs[:remaining_applications]
        
        logger.info(f"Selected {len(top_jobs)} top jobs for user {user_id}")
        
        # Step 3: Auto-apply to selected jobs
        if top_jobs:
            # Get user credentials (encrypted/secured)
            credentials = preferences.get("platform_credentials", {})
            if not credentials:
                raise SchedulerError(f"No platform credentials found for user {user_id}")
            
            # Build user profile for auto-apply
            user_profile = {
                "user_id": user_id,
                "email": user.email,
                "full_name": user.full_name or "",
                "resume_path": resume_path,
                "resume_text": resume_text,
                "skills": preferences.get("skills", []),
                "years_experience": preferences.get("years_experience", 0),
                "preferred_locations": preferences.get("preferred_locations", []),
                "preferred_salary_range": preferences.get("salary_range", {}),
                "work_authorization": preferences.get("work_authorization", True)
            }
            
            # Run auto-apply process
            logger.info(f"Starting auto-apply for {len(top_jobs)} jobs for user {user_id}")
            session = await auto_apply_to_jobs(
                job_list=[job.dict() for job in top_jobs],
                credentials=credentials,
                user_id=user_id,
                user_profile=user_profile
            )
            
            # Process results
            successful_applications = session.successful_count
            failed_applications = session.failed_count
            skipped_applications = session.skipped_count
            
            # Save application records to database
            for result in session.results:
                try:
                    job_application = JobApplication(
                        user_id=user_id,
                        job_title=result.job_title,
                        company=result.company,
                        job_url=result.job_url,
                        platform=result.platform.value,
                        status=ApplicationStatus(result.status.value),
                        applied_at=result.applied_at or datetime.utcnow(),
                        application_id=result.application_id,
                        error_message=result.error_message,
                        cover_letter_used=result.cover_letter_used,
                        session_id=session.session_id
                    )
                    db.add(job_application)
                except Exception as e:
                    logger.error(f"Failed to save application record: {e}")
            
            db.commit()
            
            # Step 4: Send comprehensive notification
            await push_notification(user_id, {
                "type": "scheduler_complete",
                "title": "Daily Job Applications Complete",
                "message": f"Applied to {successful_applications} new jobs today!",
                "details": {
                    "total_jobs_found": len(jobs),
                    "jobs_ranked": len(ranked_jobs),
                    "applications_submitted": successful_applications,
                    "applications_failed": failed_applications,
                    "applications_skipped": skipped_applications,
                    "success_rate": f"{(successful_applications / len(top_jobs) * 100):.1f}%" if top_jobs else "0%",
                    "session_id": session.session_id
                },
                "top_companies": [result.company for result in session.results[:5] if result.status.value == "applied"],
                "next_search": "Tomorrow at the same time"
            })
            
            # Update user statistics
            try:
                analytics = AnalyticsService()
                analytics.record_user_scheduler_run(user_id, {
                    "jobs_found": len(jobs),
                    "jobs_applied": successful_applications,
                    "success_rate": successful_applications / len(top_jobs) if top_jobs else 0,
                    "session_id": session.session_id,
                    "timestamp": datetime.utcnow()
                })
            except Exception as e:
                logger.error(f"Failed to update user analytics: {e}")
            
            result = {
                "status": "completed",
                "user_id": user_id,
                "jobs_found": len(jobs),
                "jobs_ranked": len(ranked_jobs),
                "jobs_selected": len(top_jobs),
                "applications_successful": successful_applications,
                "applications_failed": failed_applications,
                "applications_skipped": skipped_applications,
                "session_id": session.session_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Job search completed for user {user_id}: {result}")
            return result
        
        else:
            # No suitable jobs found after ranking
            await push_notification(user_id, {
                "type": "scheduler_no_suitable_jobs",
                "title": "No Suitable Jobs Found",
                "message": f"Found {len(jobs)} jobs, but none matched your preferences well enough for auto-apply.",
                "suggestions": [
                    "Review and adjust your job preferences",
                    "Consider manual review of available jobs",
                    "Update your resume to better match job requirements"
                ]
            })
            
            return {
                "status": "no_suitable_jobs",
                "jobs_found": len(jobs),
                "user_id": user_id
            }
    
    except Exception as e:
        logger.error(f"Job search failed for user {user_id}: {e}")
        
        # Send error notification
        try:
            await push_notification(user_id, {
                "type": "scheduler_error",
                "title": "Job Search Failed",
                "message": "Your scheduled job search encountered an error. Please check your settings.",
                "error": str(e),
                "support_action": "Contact support if this continues"
            })
        except Exception as notify_error:
            logger.error(f"Failed to send error notification: {notify_error}")
        
        raise SchedulerError(f"Job search failed for user {user_id}: {e}")
    
    finally:
        db.close()

@celery_app.task(base=SchedulerTask, name="app.tasks.scheduler.cleanup_old_sessions")
def cleanup_old_sessions():
    """Clean up old auto-apply sessions and related data."""
    logger.info("Starting cleanup of old sessions")
    
    try:
        db = next(get_database())
        
        # Define cleanup thresholds
        old_session_threshold = datetime.utcnow() - timedelta(days=SchedulerConfig.OLD_SESSION_CLEANUP_DAYS)
        
        # Clean up old job applications
        old_applications = db.query(JobApplication).filter(
            JobApplication.applied_at < old_session_threshold
        )
        
        deleted_applications = old_applications.count()
        old_applications.delete()
        
        # Commit changes
        db.commit()
        
        result = {
            "deleted_applications": deleted_applications,
            "cleanup_threshold": old_session_threshold.isoformat(),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Session cleanup completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Session cleanup failed: {e}")
        raise SchedulerError(f"Session cleanup failed: {e}")
    
    finally:
        db.close()

@celery_app.task(base=SchedulerTask, name="app.tasks.scheduler.check_session_health")
def check_session_health():
    """Check health of active auto-apply sessions and recover if needed."""
    logger.info("Checking session health")
    
    try:
        db = next(get_database())
        
        # Find sessions that might be stuck
        stuck_threshold = datetime.utcnow() - timedelta(hours=SchedulerConfig.SESSION_TIMEOUT_HOURS)
        
        stuck_sessions = db.query(JobApplication).filter(
            and_(
                JobApplication.status == ApplicationStatus.IN_PROGRESS,
                JobApplication.applied_at < stuck_threshold
            )
        ).all()
        
        recovered_sessions = 0
        
        for session in stuck_sessions:
            try:
                # Mark as failed due to timeout
                session.status = ApplicationStatus.FAILED
                session.error_message = "Session timed out"
                recovered_sessions += 1
                
                # Send notification to user
                asyncio.create_task(push_notification(str(session.user_id), {
                    "type": "session_timeout",
                    "title": "Application Session Timed Out",
                    "message": f"Application to {session.job_title} at {session.company} timed out and was marked as failed.",
                    "session_id": session.session_id
                }))
                
            except Exception as e:
                logger.error(f"Failed to recover session {session.id}: {e}")
        
        db.commit()
        
        result = {
            "stuck_sessions_found": len(stuck_sessions),
            "sessions_recovered": recovered_sessions,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Session health check completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Session health check failed: {e}")
        raise SchedulerError(f"Session health check failed: {e}")
    
    finally:
        db.close()

@celery_app.task(base=SchedulerTask, name="app.tasks.scheduler.generate_user_insights")
def generate_user_insights(user_id: str, period_days: int = 30):
    """Generate personalized insights for a user based on their application history."""
    logger.info(f"Generating insights for user {user_id}")
    
    try:
        db = next(get_database())
        
        # Get user's application history
        start_date = datetime.utcnow() - timedelta(days=period_days)
        
        applications = db.query(JobApplication).filter(
            and_(
                JobApplication.user_id == user_id,
                JobApplication.applied_at >= start_date
            )
        ).all()
        
        if not applications:
            return {"status": "no_data", "user_id": user_id}
        
        # Calculate insights
        total_applications = len(applications)
        successful_applications = len([app for app in applications if app.status == ApplicationStatus.APPLIED])
        success_rate = (successful_applications / total_applications) * 100 if total_applications > 0 else 0
        
        # Company insights
        company_stats = {}
        platform_stats = {}
        
        for app in applications:
            company_stats[app.company] = company_stats.get(app.company, 0) + 1
            platform_stats[app.platform] = platform_stats.get(app.platform, 0) + 1
        
        top_companies = sorted(company_stats.items(), key=lambda x: x[1], reverse=True)[:5]
        top_platforms = sorted(platform_stats.items(), key=lambda x: x[1], reverse=True)[:3]
        
        insights = {
            "user_id": user_id,
            "period_days": period_days,
            "total_applications": total_applications,
            "successful_applications": successful_applications,
            "success_rate": round(success_rate, 1),
            "top_companies": top_companies,
            "top_platforms": top_platforms,
            "recommendations": generate_recommendations(applications, success_rate),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Send insights notification
        asyncio.create_task(push_notification(user_id, {
            "type": "user_insights",
            "title": "Your Job Application Insights",
            "message": f"You've applied to {total_applications} jobs with a {success_rate:.1f}% success rate!",
            "insights": insights
        }))
        
        logger.info(f"Generated insights for user {user_id}: {insights}")
        return insights
        
    except Exception as e:
        logger.error(f"Failed to generate insights for user {user_id}: {e}")
        raise SchedulerError(f"Failed to generate insights: {e}")
    
    finally:
        db.close()

def generate_recommendations(applications: List[JobApplication], success_rate: float) -> List[str]:
    """Generate personalized recommendations based on application history."""
    recommendations = []
    
    if success_rate < 20:
        recommendations.append("Consider refining your resume to better match job requirements")
        recommendations.append("Review your job search criteria - you might be applying to positions that don't match your experience")
    elif success_rate < 50:
        recommendations.append("Your application strategy is showing moderate success - consider A/B testing different cover letter approaches")
        recommendations.append("Focus on companies and platforms that have shown higher success rates")
    else:
        recommendations.append("Great job! Your application strategy is working well")
        recommendations.append("Consider expanding your search to similar roles or companies")
    
    # Platform-specific recommendations
    platform_success = {}
    for app in applications:
        if app.platform not in platform_success:
            platform_success[app.platform] = {"total": 0, "successful": 0}
        platform_success[app.platform]["total"] += 1
        if app.status == ApplicationStatus.APPLIED:
            platform_success[app.platform]["successful"] += 1
    
    best_platform = None
    best_rate = 0
    for platform, stats in platform_success.items():
        if stats["total"] >= 3:  # Only consider platforms with at least 3 applications
            rate = stats["successful"] / stats["total"]
            if rate > best_rate:
                best_rate = rate
                best_platform = platform
    
    if best_platform:
        recommendations.append(f"Focus more applications on {best_platform} - it shows your highest success rate")
    
    return recommendations

# Export task functions
__all__ = [
    "run_daily_job_search",
    "run_user_job_search", 
    "cleanup_old_sessions",
    "check_session_health",
    "generate_user_insights"
] 