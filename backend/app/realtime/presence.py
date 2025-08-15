"""User presence tracking using Firebase Realtime Database."""

from datetime import datetime
from typing import Optional

from loguru import logger

from app.realtime import is_firebase_available


def set_user_online(user_id: str, metadata: Optional[dict] = None) -> bool:
    """
    Mark user as online in Firebase RTDB.
    
    Args:
        user_id: Unique user identifier
        metadata: Optional metadata (e.g., IP, user agent, location)
        
    Returns:
        True if successfully set, False otherwise
    """
    if not is_firebase_available():
        logger.warning("Firebase not available. Skipping presence update.")
        return False
    
    try:
        from firebase_admin import db
        
        ref = db.reference(f"presence/{user_id}")
        presence_data = {
            "status": "online",
            "last_seen": datetime.utcnow().isoformat(),
            "timestamp": datetime.utcnow().timestamp()
        }
        
        if metadata:
            presence_data["metadata"] = metadata
        
        ref.set(presence_data)
        logger.debug(f"User {user_id} marked as online")
        return True
        
    except Exception as e:
        logger.error(f"Failed to set user {user_id} online: {str(e)}")
        return False


def set_user_offline(user_id: str) -> bool:
    """
    Mark user as offline in Firebase RTDB.
    
    Args:
        user_id: Unique user identifier
        
    Returns:
        True if successfully set, False otherwise
    """
    if not is_firebase_available():
        logger.warning("Firebase not available. Skipping presence update.")
        return False
    
    try:
        from firebase_admin import db
        
        ref = db.reference(f"presence/{user_id}")
        ref.update({
            "status": "offline",
            "last_seen": datetime.utcnow().isoformat(),
            "timestamp": datetime.utcnow().timestamp()
        })
        logger.debug(f"User {user_id} marked as offline")
        return True
        
    except Exception as e:
        logger.error(f"Failed to set user {user_id} offline: {str(e)}")
        return False


def get_user_presence(user_id: str) -> Optional[dict]:
    """
    Get user presence status from Firebase RTDB.
    
    Args:
        user_id: Unique user identifier
        
    Returns:
        Presence data dictionary or None if not found/error
    """
    if not is_firebase_available():
        return None
    
    try:
        from firebase_admin import db
        
        ref = db.reference(f"presence/{user_id}")
        presence_data = ref.get()
        
        if presence_data:
            logger.debug(f"Retrieved presence for user {user_id}: {presence_data.get('status')}")
        
        return presence_data
        
    except Exception as e:
        logger.error(f"Failed to get presence for user {user_id}: {str(e)}")
        return None


def get_online_users() -> list[str]:
    """
    Get list of currently online user IDs.
    
    Returns:
        List of user IDs that are currently online
    """
    if not is_firebase_available():
        return []
    
    try:
        from firebase_admin import db
        
        ref = db.reference("presence")
        all_presence = ref.get()
        
        if not all_presence:
            return []
        
        online_users = []
        current_time = datetime.utcnow().timestamp()
        
        for user_id, presence_data in all_presence.items():
            if (presence_data.get("status") == "online" and 
                current_time - presence_data.get("timestamp", 0) < 300):  # 5 minutes threshold
                online_users.append(user_id)
        
        logger.debug(f"Found {len(online_users)} online users")
        return online_users
        
    except Exception as e:
        logger.error(f"Failed to get online users: {str(e)}")
        return []


def cleanup_stale_presence(max_age_seconds: int = 300) -> int:
    """
    Clean up stale presence entries (users who appear online but haven't updated recently).
    
    Args:
        max_age_seconds: Maximum age in seconds before considering presence stale
        
    Returns:
        Number of entries cleaned up
    """
    if not is_firebase_available():
        return 0
    
    try:
        from firebase_admin import db
        
        ref = db.reference("presence")
        all_presence = ref.get()
        
        if not all_presence:
            return 0
        
        current_time = datetime.utcnow().timestamp()
        cleaned_count = 0
        
        for user_id, presence_data in all_presence.items():
            last_timestamp = presence_data.get("timestamp", 0)
            
            if (presence_data.get("status") == "online" and 
                current_time - last_timestamp > max_age_seconds):
                # Mark as offline
                user_ref = db.reference(f"presence/{user_id}")
                user_ref.update({
                    "status": "offline",
                    "last_seen": datetime.utcnow().isoformat(),
                    "timestamp": current_time
                })
                cleaned_count += 1
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} stale presence entries")
        
        return cleaned_count
        
    except Exception as e:
        logger.error(f"Failed to cleanup stale presence: {str(e)}")
        return 0


def heartbeat_user(user_id: str) -> bool:
    """
    Update user's last seen timestamp (heartbeat to keep them online).
    
    Args:
        user_id: Unique user identifier
        
    Returns:
        True if successfully updated, False otherwise
    """
    if not is_firebase_available():
        return False
    
    try:
        from firebase_admin import db
        
        ref = db.reference(f"presence/{user_id}")
        ref.update({
            "timestamp": datetime.utcnow().timestamp(),
            "last_seen": datetime.utcnow().isoformat()
        })
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to update heartbeat for user {user_id}: {str(e)}")
        return False 