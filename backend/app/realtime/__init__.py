"""Firebase Realtime Database initialization and utilities."""

import os
from pathlib import Path
from typing import Optional

from loguru import logger

from app.core.config import get_settings

settings = get_settings()

# Global Firebase app instance
firebase_app: Optional[object] = None


def initialize_firebase() -> bool:
    """
    Initialize Firebase Admin SDK.
    
    Returns:
        True if initialization was successful, False otherwise
    """
    global firebase_app
    
    try:
        import firebase_admin
        from firebase_admin import credentials
        
        # Check if already initialized
        try:
            firebase_app = firebase_admin.get_app()
            logger.info("Firebase already initialized")
            return True
        except ValueError:
            # App not initialized yet
            pass
        
        # Look for service account file
        service_account_path = Path("firebase_service_account.json")
        
        if not service_account_path.exists():
            logger.warning("Firebase service account file not found. Firebase features will be disabled.")
            return False
        
        # Check for Firebase database URL in settings
        if not settings.firebase_project_id:
            logger.warning("FIREBASE_PROJECT_ID not configured. Firebase features will be disabled.")
            return False
        
        # Construct database URL from project ID if not explicitly set
        database_url = f"https://{settings.firebase_project_id}-default-rtdb.firebaseio.com/"
        
        # Initialize Firebase
        cred = credentials.Certificate(str(service_account_path))
        firebase_app = firebase_admin.initialize_app(cred, {
            "databaseURL": database_url
        })
        
        logger.info("Firebase Admin SDK initialized successfully")
        return True
        
    except ImportError:
        logger.warning("Firebase Admin SDK not installed. Install with: pip install firebase-admin")
        return False
    except Exception as e:
        logger.error(f"Failed to initialize Firebase: {str(e)}")
        return False


def get_firebase_app():
    """Get the Firebase app instance."""
    global firebase_app
    if firebase_app is None:
        initialize_firebase()
    return firebase_app


def is_firebase_enabled() -> bool:
    """Check if Firebase is properly configured and enabled."""
    return firebase_app is not None and settings.firebase_project_id is not None 