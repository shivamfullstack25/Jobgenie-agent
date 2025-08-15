"""Admin service for dashboard statistics and system management."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from loguru import logger
from sqlmodel import Session, select, func

from app.core.database import get_engine
from app.models.resume import Resume, ResumeMetadata
from app.realtime.presence import get_online_users, cleanup_stale_presence
from app.realtime.notifications import broadcast_notification, NotificationType


def get_user_summary() -> Dict:
    """
    Return summary statistics for the admin dashboard.
    
    Returns:
        Dictionary with user, resume, and application counts
    """
    try:
        engine = get_engine()
        with Session(engine) as session:
            # Count total resumes
            resume_count = session.exec(
                select(func.count(Resume.id)).where(not Resume.deleted)
            ).one()
            
            # Count resumes with parsed metadata
            parsed_resume_count = session.exec(
                select(func.count(ResumeMetadata.id))
            ).one()
            
            # Count resumes uploaded today
            today = datetime.utcnow().date()
            today_resume_count = session.exec(
                select(func.count(Resume.id)).where(
                    not Resume.deleted,
                    func.date(Resume.uploaded_at) == today
                )
            ).one()
            
            # Get online users count
            online_users = get_online_users()
            online_count = len(online_users)
            
            # TODO: Replace with actual user and application counts when user system is implemented
            # For now, we'll estimate based on resumes (assuming 1 user per resume)
            estimated_users = resume_count
            estimated_applications = resume_count * 2  # Rough estimate
            
            return {
                "total_resumes": resume_count,
                "total_users": estimated_users,
                "total_applications": estimated_applications,
                "parsed_resumes": parsed_resume_count,
                "today_resumes": today_resume_count,
                "online_users": online_count,
                "last_updated": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error getting user summary: {str(e)}")
        return {
            "total_resumes": 0,
            "total_users": 0,
            "total_applications": 0,
            "parsed_resumes": 0,
            "today_resumes": 0,
            "online_users": 0,
            "error": str(e),
            "last_updated": datetime.utcnow().isoformat()
        }


def get_recent_resumes(limit: int = 10) -> List[Dict]:
    """
    Get recently uploaded resumes.
    
    Args:
        limit: Maximum number of resumes to return
        
    Returns:
        List of recent resume data
    """
    try:
        engine = get_engine()
        with Session(engine) as session:
            # Get recent resumes with metadata
            recent_resumes = session.exec(
                select(Resume, ResumeMetadata)
                .outerjoin(ResumeMetadata, Resume.id == ResumeMetadata.resume_id)
                .where(not Resume.deleted)
                .order_by(Resume.uploaded_at.desc())
                .limit(limit)
            ).all()
            
            resume_list = []
            for resume, metadata in recent_resumes:
                resume_data = {
                    "id": resume.id,
                    "filename": resume.original_filename,
                    "uploaded_at": resume.uploaded_at.isoformat(),
                    "size_bytes": resume.size_bytes,
                    "content_type": resume.content_type,
                    "parsed": metadata is not None,
                }
                
                if metadata:
                    resume_data.update({
                        "name": metadata.name,
                        "email": metadata.email,
                        "skills_count": len(metadata.skills.split(",")) if metadata.skills else 0,
                        "years_experience": metadata.years_experience,
                        "parsed_at": metadata.parsed_at.isoformat() if metadata.parsed_at else None
                    })
                
                resume_list.append(resume_data)
            
            return resume_list
            
    except Exception as e:
        logger.error(f"Error getting recent resumes: {str(e)}")
        return []


def get_system_health() -> Dict:
    """
    Get system health metrics.
    
    Returns:
        Dictionary with system health information
    """
    try:
        # Check database connectivity
        db_healthy = False
        try:
            engine = get_engine()
            with Session(engine) as session:
                session.exec(select(1)).one()
            db_healthy = True
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
        
        # Check Firebase connectivity
        from app.realtime import is_firebase_available
        firebase_healthy = is_firebase_available()
        
        # Cleanup stale presence data
        cleaned_count = cleanup_stale_presence()
        
        return {
            "database": {
                "status": "healthy" if db_healthy else "unhealthy",
                "connected": db_healthy
            },
            "firebase": {
                "status": "healthy" if firebase_healthy else "unhealthy",
                "connected": firebase_healthy
            },
            "presence": {
                "cleaned_stale_entries": cleaned_count
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error checking system health: {str(e)}")
        return {
            "database": {"status": "unknown", "connected": False},
            "firebase": {"status": "unknown", "connected": False},
            "presence": {"cleaned_stale_entries": 0},
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


def get_analytics_data(days: int = 7) -> Dict:
    """
    Get analytics data for the specified number of days.
    
    Args:
        days: Number of days to include in analytics
        
    Returns:
        Dictionary with analytics data
    """
    try:
        engine = get_engine()
        with Session(engine) as session:
            # Calculate date range
            end_date = datetime.utcnow().date()
            start_date = end_date - timedelta(days=days)
            
            # Get daily resume uploads
            daily_uploads = []
            for i in range(days):
                day = start_date + timedelta(days=i)
                count = session.exec(
                    select(func.count(Resume.id)).where(
                        not Resume.deleted,
                        func.date(Resume.uploaded_at) == day
                    )
                ).one()
                
                daily_uploads.append({
                    "date": day.isoformat(),
                    "uploads": count
                })
            
            # Get file type distribution
            file_types = session.exec(
                select(Resume.content_type, func.count(Resume.id))
                .where(not Resume.deleted)
                .group_by(Resume.content_type)
            ).all()
            
            file_type_distribution = [
                {"type": content_type, "count": count}
                for content_type, count in file_types
            ]
            
            # Get parsing success rate
            total_resumes = session.exec(
                select(func.count(Resume.id)).where(not Resume.deleted)
            ).one()
            
            parsed_resumes = session.exec(
                select(func.count(ResumeMetadata.id))
            ).one()
            
            parsing_success_rate = (parsed_resumes / total_resumes * 100) if total_resumes > 0 else 0
            
            return {
                "daily_uploads": daily_uploads,
                "file_type_distribution": file_type_distribution,
                "parsing_success_rate": round(parsing_success_rate, 2),
                "total_resumes": total_resumes,
                "parsed_resumes": parsed_resumes,
                "date_range": {
                    "start": start_date.isoformat(),
                    "end": end_date.isoformat(),
                    "days": days
                }
            }
            
    except Exception as e:
        logger.error(f"Error getting analytics data: {str(e)}")
        return {
            "daily_uploads": [],
            "file_type_distribution": [],
            "parsing_success_rate": 0,
            "total_resumes": 0,
            "parsed_resumes": 0,
            "error": str(e)
        }


def send_system_notification(
    title: str,
    message: str,
    notification_type: NotificationType = NotificationType.SYSTEM_UPDATE,
    target_user_ids: Optional[List[str]] = None
) -> int:
    """
    Send a system notification to users.
    
    Args:
        title: Notification title
        message: Notification message
        notification_type: Type of notification
        target_user_ids: List of specific user IDs to notify (None for all online users)
        
    Returns:
        Number of users notified
    """
    try:
        if target_user_ids is None:
            # Get all online users
            target_user_ids = get_online_users()
        
        if not target_user_ids:
            logger.warning("No users to notify")
            return 0
        
        # Broadcast notification
        notified_count = broadcast_notification(
            user_ids=target_user_ids,
            notification_type=notification_type,
            title=title,
            message=message,
            data={"admin_sent": True}
        )
        
        logger.info(f"Admin notification sent to {notified_count} users: {title}")
        return notified_count
        
    except Exception as e:
        logger.error(f"Error sending system notification: {str(e)}")
        return 0


def cleanup_system_data() -> Dict:
    """
    Perform system cleanup tasks.
    
    Returns:
        Dictionary with cleanup results
    """
    try:
        # Cleanup stale presence data
        cleaned_presence = cleanup_stale_presence(max_age_seconds=300)
        
        # TODO: Add more cleanup tasks as needed
        # - Old notifications cleanup
        # - Temporary files cleanup
        # - Cache cleanup
        
        results = {
            "cleaned_presence_entries": cleaned_presence,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"System cleanup completed: {results}")
        return results
        
    except Exception as e:
        logger.error(f"Error during system cleanup: {str(e)}")
        return {
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        } 