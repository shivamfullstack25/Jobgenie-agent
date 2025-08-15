"""
Activity Logs API Endpoints for JobGenie Backend.

This module provides comprehensive API endpoints for managing and retrieving
user activity logs, including filtering, sorting, pagination, and analytics.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select, and_, or_, func, desc, asc
from pydantic import BaseModel

from app.core.dependencies import get_current_user, get_current_active_user
from app.core.database import get_session
from app.models.user import User
from app.models.activity_log import (
    UserActivityLog,
    ActivityType,
    ActivityPriority,
    ActivityLogRequest,
    ActivityLogResponse,
    ActivityLogListResponse,
    ActivityLogStatsResponse
)
from app.core.logging import get_logger, log_user_action

logger = get_logger(__name__)
router = APIRouter(prefix="/activity-logs", tags=["Activity Logs"])


# Query parameters models
class ActivityLogFilters(BaseModel):
    """Query parameters for filtering activity logs."""
    
    activity_types: Optional[List[str]] = None
    priorities: Optional[List[str]] = None
    categories: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    resource_types: Optional[List[str]] = None
    success: Optional[bool] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    search: Optional[str] = None


# =============================================================================
# ACTIVITY LOG ENDPOINTS
# =============================================================================

@router.get("/", response_model=ActivityLogListResponse)
async def get_activity_logs(
    # Pagination
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Number of logs per page"),
    
    # Filtering
    activity_type: Optional[str] = Query(None, description="Filter by activity type"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    category: Optional[str] = Query(None, description="Filter by category"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    
    # Date filtering
    start_date: Optional[datetime] = Query(None, description="Start date for filtering"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering"),
    
    # Search
    search: Optional[str] = Query(None, description="Search in title and description"),
    
    # Sorting
    sort_by: str = Query("timestamp", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    
    # Dependencies
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get activity logs for the current user with filtering and pagination.
    
    Supports comprehensive filtering by type, priority, date range, and search terms.
    """
    try:
        # Build base query
        query = select(UserActivityLog).where(UserActivityLog.user_id == current_user.id)
        
        # Apply filters
        if activity_type:
            try:
                activity_enum = ActivityType(activity_type.upper())
                query = query.where(UserActivityLog.activity_type == activity_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid activity type: {activity_type}"
                )
        
        if priority:
            try:
                priority_enum = ActivityPriority(priority.upper())
                query = query.where(UserActivityLog.priority == priority_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid priority: {priority}"
                )
        
        if category:
            query = query.where(UserActivityLog.category == category)
        
        if resource_type:
            query = query.where(UserActivityLog.resource_type == resource_type)
        
        if success is not None:
            query = query.where(UserActivityLog.success == success)
        
        # Date range filtering
        if start_date:
            query = query.where(UserActivityLog.timestamp >= start_date)
        
        if end_date:
            query = query.where(UserActivityLog.timestamp <= end_date)
        
        # Search filtering
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    UserActivityLog.title.ilike(search_term),
                    UserActivityLog.description.ilike(search_term),
                    UserActivityLog.category.ilike(search_term)
                )
            )
        
        # Get total count before pagination
        count_query = select(func.count(UserActivityLog.id)).where(
            UserActivityLog.user_id == current_user.id
        )
        # Apply same filters to count query
        if activity_type:
            count_query = count_query.where(UserActivityLog.activity_type == ActivityType(activity_type.upper()))
        if priority:
            count_query = count_query.where(UserActivityLog.priority == ActivityPriority(priority.upper()))
        if category:
            count_query = count_query.where(UserActivityLog.category == category)
        if resource_type:
            count_query = count_query.where(UserActivityLog.resource_type == resource_type)
        if success is not None:
            count_query = count_query.where(UserActivityLog.success == success)
        if start_date:
            count_query = count_query.where(UserActivityLog.timestamp >= start_date)
        if end_date:
            count_query = count_query.where(UserActivityLog.timestamp <= end_date)
        if search:
            search_term = f"%{search}%"
            count_query = count_query.where(
                or_(
                    UserActivityLog.title.ilike(search_term),
                    UserActivityLog.description.ilike(search_term),
                    UserActivityLog.category.ilike(search_term)
                )
            )
        
        total_count = db.exec(count_query).one()
        
        # Apply sorting
        if sort_order.lower() == "desc":
            sort_func = desc
        else:
            sort_func = asc
        
        if sort_by == "timestamp":
            query = query.order_by(sort_func(UserActivityLog.timestamp))
        elif sort_by == "activity_type":
            query = query.order_by(sort_func(UserActivityLog.activity_type))
        elif sort_by == "priority":
            query = query.order_by(sort_func(UserActivityLog.priority))
        elif sort_by == "title":
            query = query.order_by(sort_func(UserActivityLog.title))
        else:
            # Default to timestamp desc
            query = query.order_by(desc(UserActivityLog.timestamp))
        
        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        
        # Execute query
        logs = db.exec(query).all()
        
        # Convert to response format
        log_responses = [
            ActivityLogResponse(
                id=log.id,
                user_id=log.user_id,
                activity_type=log.activity_type.value,
                title=log.title,
                description=log.description,
                priority=log.priority.value,
                category=log.category,
                tags=log.tags,
                metadata=log.metadata,
                resource_type=log.resource_type,
                resource_id=log.resource_id,
                status=log.status,
                success=log.success,
                error_message=log.error_message,
                timestamp=log.timestamp.isoformat(),
                duration_ms=log.duration_ms,
                created_at=log.created_at.isoformat()
            )
            for log in logs
        ]
        
        # Build response
        has_more = (offset + page_size) < total_count
        
        filters_applied = {
            "activity_type": activity_type,
            "priority": priority,
            "category": category,
            "resource_type": resource_type,
            "success": success,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "search": search,
            "sort_by": sort_by,
            "sort_order": sort_order
        }
        
        logger.info(f"Retrieved {len(logs)} activity logs for user {current_user.id}")
        
        return ActivityLogListResponse(
            logs=log_responses,
            total_count=total_count,
            page_size=page_size,
            page=page,
            has_more=has_more,
            filters_applied=filters_applied
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving activity logs for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve activity logs"
        )


@router.post("/", response_model=ActivityLogResponse)
async def create_activity_log(
    log_request: ActivityLogRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Create a new activity log entry.
    
    This endpoint allows creating activity logs programmatically,
    though most logs are created automatically by the system.
    """
    try:
        # Create activity log
        activity_log = UserActivityLog(
            user_id=current_user.id,
            activity_type=log_request.activity_type,
            title=log_request.title,
            description=log_request.description,
            priority=log_request.priority,
            category=log_request.category,
            tags=log_request.tags,
            metadata=log_request.metadata,
            resource_type=log_request.resource_type,
            resource_id=log_request.resource_id,
            timestamp=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        
        db.add(activity_log)
        db.commit()
        db.refresh(activity_log)
        
        logger.info(f"Created activity log {activity_log.id} for user {current_user.id}")
        
        return ActivityLogResponse(
            id=activity_log.id,
            user_id=activity_log.user_id,
            activity_type=activity_log.activity_type.value,
            title=activity_log.title,
            description=activity_log.description,
            priority=activity_log.priority.value,
            category=activity_log.category,
            tags=activity_log.tags,
            metadata=activity_log.metadata,
            resource_type=activity_log.resource_type,
            resource_id=activity_log.resource_id,
            status=activity_log.status,
            success=activity_log.success,
            error_message=activity_log.error_message,
            timestamp=activity_log.timestamp.isoformat(),
            duration_ms=activity_log.duration_ms,
            created_at=activity_log.created_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error creating activity log for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create activity log"
        )


@router.get("/stats", response_model=ActivityLogStatsResponse)
async def get_activity_stats(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get activity statistics for the current user.
    
    Returns comprehensive analytics about user activity patterns.
    """
    try:
        # Date range for analysis
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Base query for the date range
        base_query = select(UserActivityLog).where(
            and_(
                UserActivityLog.user_id == current_user.id,
                UserActivityLog.timestamp >= start_date,
                UserActivityLog.timestamp <= end_date
            )
        )
        
        # Total activities
        total_activities = db.exec(
            select(func.count(UserActivityLog.id)).where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date
                )
            )
        ).one()
        
        # Activities by type
        type_stats = db.exec(
            select(UserActivityLog.activity_type, func.count(UserActivityLog.id))
            .where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date
                )
            )
            .group_by(UserActivityLog.activity_type)
        ).all()
        
        activities_by_type = {str(activity_type): count for activity_type, count in type_stats}
        
        # Activities by priority
        priority_stats = db.exec(
            select(UserActivityLog.priority, func.count(UserActivityLog.id))
            .where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date
                )
            )
            .group_by(UserActivityLog.priority)
        ).all()
        
        activities_by_priority = {str(priority): count for priority, count in priority_stats}
        
        # Recent activity (last 24 hours)
        recent_start = datetime.utcnow() - timedelta(hours=24)
        recent_activity_count = db.exec(
            select(func.count(UserActivityLog.id)).where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= recent_start
                )
            )
        ).one()
        
        # Success rate
        total_with_outcome = db.exec(
            select(func.count(UserActivityLog.id)).where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date,
                    UserActivityLog.success.isnot(None)
                )
            )
        ).one()
        
        successful_activities = db.exec(
            select(func.count(UserActivityLog.id)).where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date,
                    UserActivityLog.success == True
                )
            )
        ).one()
        
        success_rate = (successful_activities / total_with_outcome * 100) if total_with_outcome > 0 else 0.0
        
        # Most active day (day of week)
        day_stats = db.exec(
            select(
                func.extract('dow', UserActivityLog.timestamp).label('day_of_week'),
                func.count(UserActivityLog.id).label('activity_count')
            )
            .where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date
                )
            )
            .group_by(func.extract('dow', UserActivityLog.timestamp))
            .order_by(func.count(UserActivityLog.id).desc())
        ).first()
        
        day_names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        most_active_day = day_names[int(day_stats[0])] if day_stats else None
        
        # Most active hour
        hour_stats = db.exec(
            select(
                func.extract('hour', UserActivityLog.timestamp).label('hour'),
                func.count(UserActivityLog.id).label('activity_count')
            )
            .where(
                and_(
                    UserActivityLog.user_id == current_user.id,
                    UserActivityLog.timestamp >= start_date,
                    UserActivityLog.timestamp <= end_date
                )
            )
            .group_by(func.extract('hour', UserActivityLog.timestamp))
            .order_by(func.count(UserActivityLog.id).desc())
        ).first()
        
        most_active_hour = int(hour_stats[0]) if hour_stats else None
        
        logger.info(f"Generated activity stats for user {current_user.id}")
        
        return ActivityLogStatsResponse(
            total_activities=total_activities,
            activities_by_type=activities_by_type,
            activities_by_priority=activities_by_priority,
            recent_activity_count=recent_activity_count,
            success_rate=round(success_rate, 2),
            most_active_day=most_active_day,
            most_active_hour=most_active_hour
        )
        
    except Exception as e:
        logger.error(f"Error generating activity stats for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate activity statistics"
        )


@router.get("/types")
async def get_activity_types():
    """
    Get all available activity types.
    
    Returns a list of all supported activity types for filtering.
    """
    try:
        activity_types = [
            {
                "value": activity_type.value,
                "label": activity_type.value.replace("_", " ").title(),
                "category": _get_activity_category(activity_type)
            }
            for activity_type in ActivityType
        ]
        
        return {
            "activity_types": activity_types,
            "categories": list(set(item["category"] for item in activity_types))
        }
        
    except Exception as e:
        logger.error(f"Error retrieving activity types: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve activity types"
        )


@router.delete("/{log_id}")
async def delete_activity_log(
    log_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Delete a specific activity log entry.
    
    Users can delete their own activity log entries if needed.
    """
    try:
        # Find the activity log
        activity_log = db.exec(
            select(UserActivityLog).where(
                and_(
                    UserActivityLog.id == log_id,
                    UserActivityLog.user_id == current_user.id
                )
            )
        ).first()
        
        if not activity_log:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Activity log not found"
            )
        
        # Delete the log
        db.delete(activity_log)
        db.commit()
        
        logger.info(f"Deleted activity log {log_id} for user {current_user.id}")
        
        return {"message": "Activity log deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting activity log {log_id} for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete activity log"
        )


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def _get_activity_category(activity_type: ActivityType) -> str:
    """Get the category for an activity type."""
    
    category_mapping = {
        # Resume activities
        ActivityType.UPLOAD: "Resume",
        ActivityType.RESUME_UPDATE: "Resume",
        ActivityType.RESUME_DELETE: "Resume",
        
        # Job search activities
        ActivityType.JOB_SEARCH: "Job Search",
        ActivityType.JOB_APPLY: "Job Search",
        ActivityType.JOB_SAVE: "Job Search",
        
        # Application activities
        ActivityType.APPLICATION: "Applications",
        ActivityType.APPLICATION_SUCCESS: "Applications",
        ActivityType.APPLICATION_FAILED: "Applications",
        
        # Scheduler activities
        ActivityType.SCHEDULER: "Scheduler",
        ActivityType.SCHEDULER_START: "Scheduler",
        ActivityType.SCHEDULER_PAUSE: "Scheduler",
        ActivityType.SCHEDULER_RESUME: "Scheduler",
        ActivityType.SCHEDULER_RUN: "Scheduler",
        
        # Export activities
        ActivityType.EXPORT: "Export",
        ActivityType.EXPORT_CSV: "Export",
        ActivityType.EXPORT_PDF: "Export",
        
        # Authentication activities
        ActivityType.LOGIN: "Authentication",
        ActivityType.LOGOUT: "Authentication",
        ActivityType.REGISTER: "Authentication",
        
        # Profile activities
        ActivityType.PROFILE_UPDATE: "Profile",
        ActivityType.SETTINGS_UPDATE: "Profile",
        
        # System activities
        ActivityType.ERROR: "System",
        ActivityType.WARNING: "System",
        ActivityType.INFO: "System",
    }
    
    return category_mapping.get(activity_type, "Other")


# Export router
__all__ = ["router"] 