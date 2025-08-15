"""
Profile Management API Endpoints for JobGenie Backend.

This module provides comprehensive profile management functionality including:
- Avatar upload and management with secure file handling
- Profile information updates (name, bio, preferences, contact info)
- Profile completion tracking and analytics
- Privacy settings and notification preferences
- Professional information management
"""

import os
import uuid
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlmodel import Session, select
from pydantic import BaseModel, Field, EmailStr, validator
from PIL import Image
import magic

from app.core.dependencies import get_current_user, get_current_active_user
from app.core.database import get_session
from app.core.config import get_settings
from app.models.user import User
from app.services.activity_logger import get_activity_logger
from app.core.logging import get_logger, log_user_action

logger = get_logger(__name__)
router = APIRouter(prefix="/profile", tags=["Profile Management"])
settings = get_settings()

# Create uploads directory
UPLOAD_DIR = Path("uploads/avatars")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Request/Response models
class ProfileUpdateRequest(BaseModel):
    """Request model for profile updates."""
    
    first_name: Optional[str] = Field(None, max_length=50)
    last_name: Optional[str] = Field(None, max_length=50)
    display_name: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    current_position: Optional[str] = Field(None, max_length=100)
    current_company: Optional[str] = Field(None, max_length=100)
    years_of_experience: Optional[int] = Field(None, ge=0, le=50)
    education_level: Optional[str] = Field(None, max_length=50)
    phone_number: Optional[str] = Field(None, max_length=20)
    linkedin_url: Optional[str] = Field(None, max_length=500)
    github_url: Optional[str] = Field(None, max_length=500)
    portfolio_url: Optional[str] = Field(None, max_length=500)
    
    @validator('linkedin_url', 'github_url', 'portfolio_url')
    def validate_urls(cls, v):
        if v and not (v.startswith('http://') or v.startswith('https://')):
            v = f'https://{v}'
        return v


class JobPreferencesRequest(BaseModel):
    """Request model for job preferences updates."""
    
    preferred_locations: Optional[List[str]] = Field(default_factory=list)
    preferred_job_types: Optional[List[str]] = Field(default_factory=list)
    preferred_industries: Optional[List[str]] = Field(default_factory=list)
    skills: Optional[List[str]] = Field(default_factory=list)
    salary_expectations: Optional[Dict[str, Any]] = Field(default_factory=dict)
    job_preferences: Optional[Dict[str, Any]] = Field(default_factory=dict)


class NotificationPreferencesRequest(BaseModel):
    """Request model for notification preferences."""
    
    email_notifications: bool = True
    browser_notifications: bool = True
    scheduler_notifications: bool = True
    application_notifications: bool = True
    job_match_notifications: bool = True
    marketing_emails: bool = False


class PrivacySettingsRequest(BaseModel):
    """Request model for privacy settings."""
    
    profile_visibility: str = Field("private", regex="^(public|private|contacts)$")
    show_email: bool = False
    show_phone: bool = False
    show_location: bool = True
    allow_recruiter_contact: bool = True


class ProfileResponse(BaseModel):
    """Response model for profile information."""
    
    id: str
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    display_name: Optional[str]
    full_name: str
    bio: Optional[str]
    avatar_url: Optional[str]
    current_position: Optional[str]
    current_company: Optional[str]
    years_of_experience: Optional[int]
    education_level: Optional[str]
    phone_number: Optional[str]
    linkedin_url: Optional[str]
    github_url: Optional[str]
    portfolio_url: Optional[str]
    preferred_locations: List[str]
    preferred_job_types: List[str]
    preferred_industries: List[str]
    skills: List[str]
    salary_expectations: Optional[Dict[str, Any]]
    job_preferences: Dict[str, Any]
    notification_preferences: Dict[str, Any]
    privacy_settings: Dict[str, Any]
    profile_completed: bool
    profile_completion_percentage: int
    profile_last_updated: Optional[datetime]
    avatar_last_updated: Optional[datetime]
    created_at: datetime
    is_active: bool


class AvatarUploadResponse(BaseModel):
    """Response model for avatar upload."""
    
    message: str
    avatar_url: str
    filename: str
    file_size: int


# =============================================================================
# PROFILE MANAGEMENT ENDPOINTS
# =============================================================================

@router.get("/", response_model=ProfileResponse)
async def get_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get current user's complete profile information.
    
    Returns comprehensive profile data including personal info,
    preferences, settings, and completion status.
    """
    try:
        # Calculate profile completion
        completion_percentage = current_user.calculate_profile_completion()
        
        # Update completion in database if needed
        if current_user.profile_completion_percentage != completion_percentage:
            current_user.profile_completion_percentage = completion_percentage
            current_user.profile_completed = completion_percentage >= 80
            db.commit()
        
        logger.info(f"Retrieved profile for user {current_user.id}")
        
        return ProfileResponse(
            id=current_user.id,
            email=current_user.email,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            display_name=current_user.display_name,
            full_name=current_user.get_full_name(),
            bio=current_user.bio,
            avatar_url=current_user.get_avatar_url(),
            current_position=current_user.current_position,
            current_company=current_user.current_company,
            years_of_experience=current_user.years_of_experience,
            education_level=current_user.education_level,
            phone_number=current_user.phone_number,
            linkedin_url=current_user.linkedin_url,
            github_url=current_user.github_url,
            portfolio_url=current_user.portfolio_url,
            preferred_locations=current_user.preferred_locations,
            preferred_job_types=current_user.preferred_job_types,
            preferred_industries=current_user.preferred_industries,
            skills=current_user.skills,
            salary_expectations=current_user.salary_expectations,
            job_preferences=current_user.job_preferences,
            notification_preferences=current_user.notification_preferences,
            privacy_settings=current_user.privacy_settings,
            profile_completed=current_user.profile_completed,
            profile_completion_percentage=current_user.profile_completion_percentage,
            profile_last_updated=current_user.profile_last_updated,
            avatar_last_updated=current_user.avatar_last_updated,
            created_at=current_user.created_at,
            is_active=current_user.is_active
        )
        
    except Exception as e:
        logger.error(f"Error retrieving profile for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve profile information"
        )


@router.patch("/update", response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileUpdateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Update user profile information.
    
    Updates personal and professional information with activity logging.
    """
    try:
        updated_fields = []
        
        # Update profile fields
        for field, value in profile_data.dict(exclude_unset=True).items():
            if hasattr(current_user, field) and getattr(current_user, field) != value:
                setattr(current_user, field, value)
                updated_fields.append(field)
        
        if updated_fields:
            current_user.profile_last_updated = datetime.utcnow()
            
            # Recalculate profile completion
            current_user.calculate_profile_completion()
            
            db.commit()
            db.refresh(current_user)
            
            # Log activity
            activity_logger = get_activity_logger(db)
            activity_logger.log_profile_update(
                user_id=current_user.id,
                updated_fields=updated_fields
            )
            
            logger.info(f"Updated profile for user {current_user.id}: {updated_fields}")
        
        # Return updated profile
        return await get_profile(current_user, db)
        
    except Exception as e:
        logger.error(f"Error updating profile for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )


@router.post("/avatar", response_model=AvatarUploadResponse)
async def upload_avatar(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Upload and set user avatar/profile picture.
    
    Supports JPEG, PNG, and WebP formats with automatic resizing and optimization.
    """
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file type. Please upload an image file."
            )
        
        # Check file size (max 5MB)
        file_content = await file.read()
        file_size = len(file_content)
        if file_size > 5 * 1024 * 1024:  # 5MB
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File too large. Maximum size is 5MB."
            )
        
        # Validate file content using python-magic
        file_type = magic.from_buffer(file_content, mime=True)
        allowed_types = ["image/jpeg", "image/png", "image/webp"]
        if file_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file format. Supported formats: JPEG, PNG, WebP."
            )
        
        # Create user directory
        user_dir = UPLOAD_DIR / current_user.id
        user_dir.mkdir(exist_ok=True)
        
        # Generate unique filename
        file_extension = file.filename.split(".")[-1].lower()
        unique_filename = f"avatar_{uuid.uuid4().hex}.{file_extension}"
        file_path = user_dir / unique_filename
        
        # Save and process image
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)
        
        # Resize and optimize image
        try:
            with Image.open(file_path) as img:
                # Convert to RGB if necessary
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # Resize to 300x300 maintaining aspect ratio
                img.thumbnail((300, 300), Image.Resampling.LANCZOS)
                
                # Save optimized image
                optimized_path = user_dir / f"optimized_{unique_filename}"
                img.save(optimized_path, "JPEG", quality=85, optimize=True)
                
                # Remove original and rename optimized
                file_path.unlink()
                optimized_path.rename(file_path)
                
        except Exception as img_error:
            logger.warning(f"Image optimization failed for user {current_user.id}: {img_error}")
            # Continue with original file if optimization fails
        
        # Remove old avatar if exists
        if current_user.avatar_filename:
            old_avatar_path = user_dir / current_user.avatar_filename
            if old_avatar_path.exists():
                old_avatar_path.unlink()
        
        # Update user record
        avatar_url = f"/api/v1/profile/avatar/{current_user.id}/{unique_filename}"
        current_user.avatar_url = avatar_url
        current_user.avatar_filename = unique_filename
        current_user.avatar_last_updated = datetime.utcnow()
        current_user.profile_last_updated = datetime.utcnow()
        
        # Recalculate profile completion
        current_user.calculate_profile_completion()
        
        db.commit()
        
        # Log activity
        activity_logger = get_activity_logger(db)
        activity_logger.log_activity(
            user_id=current_user.id,
            activity_type="PROFILE_UPDATE",
            title="Avatar uploaded",
            description=f"Uploaded new profile picture: {file.filename}",
            metadata={
                "original_filename": file.filename,
                "saved_filename": unique_filename,
                "file_size": file_size,
                "file_type": file_type
            },
            resource_type="avatar",
            resource_id=unique_filename
        )
        
        logger.info(f"Avatar uploaded for user {current_user.id}: {unique_filename}")
        
        return AvatarUploadResponse(
            message="Avatar uploaded successfully",
            avatar_url=avatar_url,
            filename=unique_filename,
            file_size=file_size
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading avatar for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload avatar"
        )


@router.get("/avatar/{user_id}/{filename}")
async def get_avatar(user_id: str, filename: str):
    """
    Serve user avatar files.
    
    Returns the avatar image file for the specified user.
    """
    try:
        file_path = UPLOAD_DIR / user_id / filename
        
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Avatar not found"
            )
        
        return FileResponse(
            path=file_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "max-age=3600"}  # Cache for 1 hour
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving avatar {user_id}/{filename}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to serve avatar"
        )


@router.delete("/avatar")
async def delete_avatar(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Delete user's current avatar.
    
    Removes the avatar file and resets the avatar URL to default.
    """
    try:
        if not current_user.avatar_filename:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No avatar to delete"
            )
        
        # Remove avatar file
        user_dir = UPLOAD_DIR / current_user.id
        avatar_path = user_dir / current_user.avatar_filename
        if avatar_path.exists():
            avatar_path.unlink()
        
        # Update user record
        old_filename = current_user.avatar_filename
        current_user.avatar_url = None
        current_user.avatar_filename = None
        current_user.avatar_last_updated = datetime.utcnow()
        current_user.profile_last_updated = datetime.utcnow()
        
        # Recalculate profile completion
        current_user.calculate_profile_completion()
        
        db.commit()
        
        # Log activity
        activity_logger = get_activity_logger(db)
        activity_logger.log_activity(
            user_id=current_user.id,
            activity_type="PROFILE_UPDATE",
            title="Avatar deleted",
            description="Removed profile picture",
            metadata={"deleted_filename": old_filename},
            resource_type="avatar"
        )
        
        logger.info(f"Avatar deleted for user {current_user.id}: {old_filename}")
        
        return {"message": "Avatar deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting avatar for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete avatar"
        )


@router.patch("/job-preferences")
async def update_job_preferences(
    preferences: JobPreferencesRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Update user's job search preferences.
    
    Updates job-related preferences including locations, job types, skills, etc.
    """
    try:
        updated_fields = []
        
        # Update job preference fields
        for field, value in preferences.dict(exclude_unset=True).items():
            if hasattr(current_user, field) and getattr(current_user, field) != value:
                setattr(current_user, field, value)
                updated_fields.append(field)
        
        if updated_fields:
            current_user.profile_last_updated = datetime.utcnow()
            
            # Recalculate profile completion
            current_user.calculate_profile_completion()
            
            db.commit()
            
            # Log activity
            activity_logger = get_activity_logger(db)
            activity_logger.log_activity(
                user_id=current_user.id,
                activity_type="SETTINGS_UPDATE",
                title="Job preferences updated",
                description=f"Updated job preferences: {', '.join(updated_fields)}",
                metadata={"updated_fields": updated_fields},
                category="Profile"
            )
            
            logger.info(f"Updated job preferences for user {current_user.id}: {updated_fields}")
        
        return {"message": "Job preferences updated successfully"}
        
    except Exception as e:
        logger.error(f"Error updating job preferences for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update job preferences"
        )


@router.patch("/notifications")
async def update_notification_preferences(
    preferences: NotificationPreferencesRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Update user's notification preferences.
    
    Controls email, browser, and system notification settings.
    """
    try:
        current_user.notification_preferences = preferences.dict()
        current_user.profile_last_updated = datetime.utcnow()
        
        db.commit()
        
        # Log activity
        activity_logger = get_activity_logger(db)
        activity_logger.log_activity(
            user_id=current_user.id,
            activity_type="SETTINGS_UPDATE",
            title="Notification preferences updated",
            description="Updated notification settings",
            metadata=preferences.dict(),
            category="Profile"
        )
        
        logger.info(f"Updated notification preferences for user {current_user.id}")
        
        return {"message": "Notification preferences updated successfully"}
        
    except Exception as e:
        logger.error(f"Error updating notification preferences for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification preferences"
        )


@router.patch("/privacy")
async def update_privacy_settings(
    settings_data: PrivacySettingsRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Update user's privacy settings.
    
    Controls profile visibility and data sharing preferences.
    """
    try:
        current_user.privacy_settings = settings_data.dict()
        current_user.profile_last_updated = datetime.utcnow()
        
        db.commit()
        
        # Log activity
        activity_logger = get_activity_logger(db)
        activity_logger.log_activity(
            user_id=current_user.id,
            activity_type="SETTINGS_UPDATE",
            title="Privacy settings updated",
            description="Updated privacy and visibility settings",
            metadata=settings_data.dict(),
            category="Profile"
        )
        
        logger.info(f"Updated privacy settings for user {current_user.id}")
        
        return {"message": "Privacy settings updated successfully"}
        
    except Exception as e:
        logger.error(f"Error updating privacy settings for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update privacy settings"
        )


@router.get("/completion")
async def get_profile_completion(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_session)
):
    """
    Get profile completion status and suggestions.
    
    Returns completion percentage and recommendations for improvement.
    """
    try:
        completion_percentage = current_user.calculate_profile_completion()
        
        # Generate completion suggestions
        suggestions = []
        
        if not current_user.first_name:
            suggestions.append("Add your first name")
        if not current_user.last_name:
            suggestions.append("Add your last name")
        if not current_user.bio:
            suggestions.append("Write a professional bio")
        if not current_user.avatar_url:
            suggestions.append("Upload a profile picture")
        if not current_user.current_position:
            suggestions.append("Add your current position")
        if not current_user.skills:
            suggestions.append("List your skills")
        if not current_user.preferred_locations:
            suggestions.append("Set your preferred job locations")
        if not current_user.linkedin_url:
            suggestions.append("Add your LinkedIn profile")
        
        return {
            "completion_percentage": completion_percentage,
            "is_completed": current_user.profile_completed,
            "suggestions": suggestions[:3],  # Top 3 suggestions
            "last_updated": current_user.profile_last_updated
        }
        
    except Exception as e:
        logger.error(f"Error getting profile completion for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get profile completion status"
        )


# Export router
__all__ = ["router"] 