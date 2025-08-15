"""Admin API routes for dashboard and system management."""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlmodel import Session
from typing import Dict, Any, Optional
from app.admin.admin_service import (
    get_user_summary,
    get_system_health,
    get_analytics_data,
    get_all_presence,
    get_all_notifications,
    mark_notification_read,
    mark_notification_unread,
    cleanup_stale_presence,
    cleanup_old_notifications,
    broadcast_notification
)
from app.core.database import get_session
from app.core.dependencies import get_current_admin_user
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/summary")
async def admin_summary(
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Get admin dashboard summary (admin only).
    
    Args:
        admin_user: Current admin user (validates admin access)
        db: Database session
    
    Returns:
        Admin dashboard summary data
    
    Raises:
        HTTPException: If user is not admin
    """
    return await get_user_summary(db)


@router.get("/health")
async def system_health(
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Get system health status (admin only).
    
    Args:
        admin_user: Current admin user
        db: Database session
    
    Returns:
        System health data
    """
    return await get_system_health(db)


@router.get("/analytics")
async def analytics_data(
    days: int = 30,
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Get analytics data for the specified period (admin only).
    
    Args:
        days: Number of days to include in analytics (default: 30)
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Analytics data
    """
    return await get_analytics_data(db, days)


@router.get("/presence")
async def user_presence(
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, Any]:
    """
    Get all user presence data (admin only).
    
    Args:
        admin_user: Current admin user
    
    Returns:
        User presence data from Firebase
    """
    return await get_all_presence()


@router.get("/notifications")
async def admin_notifications(
    limit: int = 50,
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, Any]:
    """
    Get admin notifications (admin only).
    
    Args:
        limit: Maximum number of notifications to return
        admin_user: Current admin user
    
    Returns:
        Admin notifications from Firebase
    """
    return await get_all_notifications(limit)


@router.put("/notifications/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: str,
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, str]:
    """
    Mark notification as read (admin only).
    
    Args:
        notification_id: Notification ID to mark as read
        admin_user: Current admin user
    
    Returns:
        Success message
    """
    success = await mark_notification_read(notification_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    return {"message": "Notification marked as read"}


@router.put("/notifications/{notification_id}/unread")
async def mark_notification_as_unread(
    notification_id: str,
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, str]:
    """
    Mark notification as unread (admin only).
    
    Args:
        notification_id: Notification ID to mark as unread
        admin_user: Current admin user
    
    Returns:
        Success message
    """
    success = await mark_notification_unread(notification_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    return {"message": "Notification marked as unread"}


@router.post("/notifications/broadcast")
async def broadcast_admin_notification(
    notification_data: Dict[str, Any],
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, str]:
    """
    Broadcast notification to all admins (admin only).
    
    Args:
        notification_data: Notification data to broadcast
        admin_user: Current admin user
    
    Returns:
        Success message
    """
    # Validate notification data
    required_fields = ["type", "title", "message"]
    for field in required_fields:
        if field not in notification_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required field: {field}"
            )
    
    # Add sender information
    notification_data["sender"] = admin_user.username
    notification_data["sender_id"] = admin_user.id
    
    success = await broadcast_notification(notification_data)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to broadcast notification"
        )
    
    return {"message": "Notification broadcasted successfully"}


@router.post("/cleanup/presence")
async def cleanup_presence_data(
    background_tasks: BackgroundTasks,
    hours: int = 24,
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, str]:
    """
    Cleanup stale presence data (admin only).
    
    Args:
        background_tasks: FastAPI background tasks
        hours: Hours after which presence is considered stale (default: 24)
        admin_user: Current admin user
    
    Returns:
        Success message
    """
    background_tasks.add_task(cleanup_stale_presence, hours)
    return {"message": f"Presence cleanup scheduled for data older than {hours} hours"}


@router.post("/cleanup/notifications")
async def cleanup_notifications_data(
    background_tasks: BackgroundTasks,
    days: int = 30,
    admin_user: User = Depends(get_current_admin_user)
) -> Dict[str, str]:
    """
    Cleanup old notifications (admin only).
    
    Args:
        background_tasks: FastAPI background tasks
        days: Days after which notifications are cleaned up (default: 30)
        admin_user: Current admin user
    
    Returns:
        Success message
    """
    background_tasks.add_task(cleanup_old_notifications, days)
    return {"message": f"Notifications cleanup scheduled for data older than {days} days"}


@router.get("/stats")
async def admin_stats(
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Get comprehensive admin statistics (admin only).
    
    Args:
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Combined statistics from multiple sources
    """
    # Get data from multiple sources
    summary_data = await get_user_summary(db)
    health_data = await get_system_health(db)
    analytics_data_result = await get_analytics_data(db, 7)  # Last 7 days
    presence_data = await get_all_presence()
    
    return {
        "summary": summary_data,
        "health": health_data,
        "analytics": analytics_data_result,
        "presence": presence_data,
        "generated_by": admin_user.username,
        "generated_at": "2024-01-15T12:00:00Z"  # Would use actual timestamp
    }


# Additional admin endpoints for user management
@router.get("/users/active")
async def get_active_users_count(
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, int]:
    """
    Get count of active users (admin only).
    
    Args:
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Active users count
    """
    from sqlmodel import select, func
    from app.models.user import User as UserModel
    
    active_count = db.exec(
        select(func.count(UserModel.id)).where(UserModel.is_active == True)
    ).first()
    
    total_count = db.exec(
        select(func.count(UserModel.id))
    ).first()
    
    return {
        "active_users": active_count or 0,
        "total_users": total_count or 0,
        "inactive_users": (total_count or 0) - (active_count or 0)
    }


@router.get("/users/recent")
async def get_recent_users(
    limit: int = 10,
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
) -> Dict[str, Any]:
    """
    Get recently registered users (admin only).
    
    Args:
        limit: Maximum number of users to return
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Recent users data
    """
    from sqlmodel import select
    from app.models.user import User as UserModel
    
    statement = (
        select(UserModel)
        .order_by(UserModel.created_at.desc())
        .limit(limit)
    )
    
    recent_users = db.exec(statement).all()
    
    return {
        "recent_users": [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "created_at": user.created_at.isoformat(),
                "is_admin": user.is_admin,
                "is_active": user.is_active
            }
            for user in recent_users
        ],
        "count": len(recent_users)
    } 