"""
Resume Management API for JobGenie Backend.

This module provides comprehensive CRUD operations for user resume management,
including secure file upload, metadata management, default resume selection,
and integration with AI analysis services.
"""

import hashlib
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import uuid4

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.responses import FileResponse
from sqlmodel import Session, select, and_, desc
from pydantic import BaseModel

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.config import get_settings
from app.core.logging import get_logger, log_user_action, log_performance
from app.models.user import User
from app.models.user_resume import (
    UserResume, 
    UserResumeCreate, 
    UserResumeUpdate, 
    UserResumeResponse,
    UserResumeListResponse
)
from app.utils.retry import retry_async, RetryError
from app.services.file_storage import FileStorageService
from app.services.resume_analyzer import analyze_resume_background

logger = get_logger("jobgenie.api.resumes")
router = APIRouter(prefix="/resumes", tags=["Resume Management"])
settings = get_settings()

# File validation constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt', '.rtf'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'application/rtf'
}

class ResumeUploadRequest(BaseModel):
    """Request schema for resume upload with metadata."""
    tags: Optional[List[str]] = None
    description: Optional[str] = None

class MessageResponse(BaseModel):
    """Generic message response schema."""
    message: str
    data: Optional[Dict[str, Any]] = None

def validate_file(file: UploadFile) -> None:
    """
    Validate uploaded file format, size, and security.
    
    Args:
        file: Uploaded file to validate
        
    Raises:
        HTTPException: If file validation fails
    """
    # Check file size
    if hasattr(file, 'size') and file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Check filename
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required"
        )
    
    # Check file extension
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not supported. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check MIME type if available
    if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Content-Type: {file.content_type}"
        )

def calculate_file_checksum(file_path: str) -> str:
    """Calculate SHA256 checksum of a file."""
    hash_sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()

async def save_uploaded_file(file: UploadFile, user_id: str) -> tuple[str, str, int, str]:
    """
    Save uploaded file securely to disk.
    
    Args:
        file: Uploaded file
        user_id: ID of the user uploading the file
        
    Returns:
        Tuple of (stored_filename, file_path, file_size, checksum)
    """
    # Create user directory
    user_dir = Path(settings.UPLOAD_DIRECTORY) / str(user_id) / "resumes"
    user_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate secure filename
    file_extension = Path(file.filename).suffix.lower()
    stored_filename = f"{uuid4()}{file_extension}"
    file_path = user_dir / stored_filename
    
    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
        file_size = len(content)
    
    # Calculate checksum
    checksum = calculate_file_checksum(str(file_path))
    
    return stored_filename, str(file_path), file_size, checksum

async def check_duplicate_resume(db: Session, user_id: str, checksum: str) -> Optional[UserResume]:
    """Check if a resume with the same checksum already exists for the user."""
    return db.exec(
        select(UserResume).where(
            and_(
                UserResume.user_id == user_id,
                UserResume.checksum_sha256 == checksum,
                UserResume.is_active == True
            )
        )
    ).first()

@router.post("/upload", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
@log_performance("resume_upload")
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    description: Optional[str] = Query(None, description="Resume description"),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a new resume for the authenticated user.
    
    Args:
        file: Resume file (PDF, DOC, DOCX, TXT, RTF)
        tags: Optional comma-separated tags for categorization
        description: Optional description of the resume
        db: Database session
        current_user: Authenticated user
        background_tasks: Background task processor
        
    Returns:
        Success message with resume metadata
        
    Raises:
        HTTPException: If upload fails or validation errors occur
    """
    try:
        # Validate file
        validate_file(file)
        
        # Parse tags
        parsed_tags = []
        if tags:
            parsed_tags = [tag.strip().title() for tag in tags.split(',') if tag.strip()]
            parsed_tags = list(set(parsed_tags))  # Remove duplicates
        
        # Save file with retry logic
        try:
            stored_filename, file_path, file_size, checksum = await retry_async(
                save_uploaded_file,
                file, current_user.id,
                retries=3,
                delay=1.0,
                exceptions=(OSError, IOError)
            )
        except RetryError as e:
            logger.error(
                f"Failed to save uploaded file after retries: {e}",
                extra={
                    "user_id": current_user.id,
                    "filename": file.filename,
                    "attempts": e.attempts
                }
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save uploaded file. Please try again."
            )
        
        # Check for duplicate
        existing_resume = await check_duplicate_resume(db, current_user.id, checksum)
        if existing_resume:
            # Remove the uploaded file since it's a duplicate
            try:
                os.remove(file_path)
            except OSError:
                pass
            
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"This resume already exists: {existing_resume.filename}"
            )
        
        # Check if this should be the default resume
        existing_resumes_count = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.user_id == current_user.id,
                    UserResume.is_active == True
                )
            )
        ).first()
        
        is_first_resume = existing_resumes_count is None
        
        # Create resume record
        resume = UserResume(
            user_id=current_user.id,
            filename=file.filename,
            stored_filename=stored_filename,
            file_path=file_path,
            file_size=file_size,
            content_type=file.content_type or 'application/octet-stream',
            checksum_sha256=checksum,
            tags=parsed_tags if parsed_tags else None,
            description=description,
            is_default=is_first_resume,
            uploaded_at=datetime.utcnow()
        )
        
        # Save to database
        db.add(resume)
        db.commit()
        db.refresh(resume)
        
        # Schedule background analysis
        background_tasks.add_task(analyze_resume_background, resume.id)
        
        # Log user action
        log_user_action(
            "resume_uploaded",
            user_id=current_user.id,
            resume_id=resume.id,
            filename=file.filename,
            file_size_mb=round(file_size / (1024 * 1024), 2),
            tags=parsed_tags,
            is_default=is_first_resume
        )
        
        logger.info(
            f"Resume uploaded successfully: {file.filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume.id,
                "filename": file.filename,
                "file_size_bytes": file_size,
                "is_default": is_first_resume,
                "tags": parsed_tags
            }
        )
        
        return MessageResponse(
            message="Resume uploaded successfully",
            data={
                "resume_id": resume.id,
                "filename": resume.filename,
                "is_default": resume.is_default,
                "tags": resume.tags or [],
                "analysis_scheduled": True
            }
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(
            f"Unexpected error during resume upload: {str(e)}",
            extra={
                "user_id": current_user.id,
                "filename": file.filename if file else None,
                "error": str(e)
            },
            exc_info=True
        )
        
        # Clean up file if it was saved
        if 'file_path' in locals():
            try:
                os.remove(file_path)
            except OSError:
                pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while uploading the resume"
        )

@router.get("/", response_model=UserResumeListResponse)
@log_performance("get_user_resumes")
async def get_user_resumes(
    include_inactive: bool = Query(False, description="Include inactive resumes"),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get all resumes for the authenticated user.
    
    Args:
        include_inactive: Whether to include inactive resumes
        db: Database session
        current_user: Authenticated user
        
    Returns:
        List of user resumes with metadata
    """
    try:
        # Build query
        query = select(UserResume).where(UserResume.user_id == current_user.id)
        
        if not include_inactive:
            query = query.where(UserResume.is_active == True)
        
        # Order by default first, then by upload date
        query = query.order_by(desc(UserResume.is_default), desc(UserResume.uploaded_at))
        
        # Execute query
        resumes = db.exec(query).all()
        
        # Find default resume
        default_resume_id = None
        for resume in resumes:
            if resume.is_default:
                default_resume_id = resume.id
                break
        
        # Convert to response format
        resume_responses = []
        for resume in resumes:
            resume_responses.append(UserResumeResponse(
                id=resume.id,
                filename=resume.filename,
                file_size_mb=resume.size_mb,
                content_type=resume.content_type,
                tags=resume.tags or [],
                description=resume.description,
                is_default=resume.is_default,
                is_active=resume.is_active,
                uploaded_at=resume.uploaded_at,
                updated_at=resume.updated_at,
                last_used_at=resume.last_used_at,
                application_count=resume.application_count,
                download_count=resume.download_count,
                skills_extracted=resume.skills_extracted or [],
                is_analyzed=resume.is_analyzed,
                file_extension=resume.file_extension
            ))
        
        logger.info(
            f"Retrieved {len(resumes)} resumes for user",
            extra={
                "user_id": current_user.id,
                "resume_count": len(resumes),
                "include_inactive": include_inactive,
                "default_resume_id": default_resume_id
            }
        )
        
        return UserResumeListResponse(
            resumes=resume_responses,
            total_count=len(resumes),
            default_resume_id=default_resume_id
        )
        
    except Exception as e:
        logger.error(
            f"Error retrieving user resumes: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve resumes"
        )

@router.patch("/{resume_id}/default", response_model=MessageResponse)
@log_performance("set_default_resume")
async def set_default_resume(
    resume_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Set a specific resume as the default for the user.
    
    Args:
        resume_id: ID of the resume to set as default
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If resume not found or permission denied
    """
    try:
        # Find the resume
        resume = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.id == resume_id,
                    UserResume.user_id == current_user.id,
                    UserResume.is_active == True
                )
            )
        ).first()
        
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
        
        # If already default, no action needed
        if resume.is_default:
            return MessageResponse(
                message="Resume is already set as default",
                data={"resume_id": resume_id}
            )
        
        # Begin transaction to ensure atomicity
        # First, unset current default
        current_default = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.user_id == current_user.id,
                    UserResume.is_default == True,
                    UserResume.is_active == True
                )
            )
        ).first()
        
        if current_default:
            current_default.unset_as_default()
            db.add(current_default)
        
        # Set new default
        resume.set_as_default()
        db.add(resume)
        
        # Commit transaction
        db.commit()
        
        # Log user action
        log_user_action(
            "default_resume_changed",
            user_id=current_user.id,
            old_default_id=current_default.id if current_default else None,
            new_default_id=resume_id,
            resume_filename=resume.filename
        )
        
        logger.info(
            f"Default resume updated: {resume.filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "filename": resume.filename,
                "previous_default_id": current_default.id if current_default else None
            }
        )
        
        return MessageResponse(
            message="Default resume updated successfully",
            data={
                "resume_id": resume_id,
                "filename": resume.filename
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        
        logger.error(
            f"Error setting default resume: {str(e)}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update default resume"
        )

@router.patch("/{resume_id}", response_model=MessageResponse)
@log_performance("update_resume")
async def update_resume(
    resume_id: str,
    update_data: UserResumeUpdate,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Update resume metadata.
    
    Args:
        resume_id: ID of the resume to update
        update_data: Updated resume metadata
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Success message with updated data
    """
    try:
        # Find the resume
        resume = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.id == resume_id,
                    UserResume.user_id == current_user.id
                )
            )
        ).first()
        
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
        
        # Update fields
        updated_fields = []
        
        if update_data.tags is not None:
            resume.tags = update_data.tags
            updated_fields.append("tags")
        
        if update_data.description is not None:
            resume.description = update_data.description
            updated_fields.append("description")
        
        if update_data.is_active is not None:
            resume.is_active = update_data.is_active
            updated_fields.append("is_active")
            
            # If deactivating the default resume, unset default
            if not update_data.is_active and resume.is_default:
                resume.is_default = False
                updated_fields.append("is_default (unset due to deactivation)")
        
        resume.updated_at = datetime.utcnow()
        
        # Save changes
        db.add(resume)
        db.commit()
        
        # Log user action
        log_user_action(
            "resume_updated",
            user_id=current_user.id,
            resume_id=resume_id,
            updated_fields=updated_fields,
            filename=resume.filename
        )
        
        logger.info(
            f"Resume updated: {resume.filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "updated_fields": updated_fields
            }
        )
        
        return MessageResponse(
            message="Resume updated successfully",
            data={
                "resume_id": resume_id,
                "updated_fields": updated_fields,
                "resume": resume.to_dict()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        
        logger.error(
            f"Error updating resume: {str(e)}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update resume"
        )

@router.delete("/{resume_id}", response_model=MessageResponse)
@log_performance("delete_resume")
async def delete_resume(
    resume_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a resume for the authenticated user.
    
    Args:
        resume_id: ID of the resume to delete
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If resume not found or is the only resume
    """
    try:
        # Find the resume
        resume = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.id == resume_id,
                    UserResume.user_id == current_user.id,
                    UserResume.is_active == True
                )
            )
        ).first()
        
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
        
        # Check if this is the user's only active resume
        active_resume_count = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.user_id == current_user.id,
                    UserResume.is_active == True
                )
            )
        ).all()
        
        if len(active_resume_count) == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your only resume. Upload another resume first."
            )
        
        was_default = resume.is_default
        filename = resume.filename
        file_path = resume.file_path
        
        # Mark as inactive instead of hard delete for audit trail
        resume.is_active = False
        resume.is_default = False
        resume.updated_at = datetime.utcnow()
        
        # If this was the default resume, set another as default
        if was_default:
            # Find another active resume to set as default
            other_resume = db.exec(
                select(UserResume).where(
                    and_(
                        UserResume.user_id == current_user.id,
                        UserResume.is_active == True,
                        UserResume.id != resume_id
                    )
                ).order_by(desc(UserResume.uploaded_at))
            ).first()
            
            if other_resume:
                other_resume.set_as_default()
                db.add(other_resume)
        
        # Save changes
        db.add(resume)
        db.commit()
        
        # Delete physical file with retry logic
        try:
            await retry_async(
                lambda: os.remove(file_path) if os.path.exists(file_path) else None,
                retries=3,
                delay=1.0,
                exceptions=(OSError, IOError)
            )
        except RetryError as e:
            logger.warning(
                f"Failed to delete physical file after retries: {file_path}",
                extra={
                    "user_id": current_user.id,
                    "resume_id": resume_id,
                    "file_path": file_path,
                    "attempts": e.attempts
                }
            )
            # Continue even if file deletion fails
        
        # Log user action
        log_user_action(
            "resume_deleted",
            user_id=current_user.id,
            resume_id=resume_id,
            filename=filename,
            was_default=was_default
        )
        
        logger.info(
            f"Resume deleted: {filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "filename": filename,
                "was_default": was_default
            }
        )
        
        return MessageResponse(
            message="Resume deleted successfully",
            data={
                "deleted_resume_id": resume_id,
                "filename": filename,
                "was_default": was_default
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        
        logger.error(
            f"Error deleting resume: {str(e)}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete resume"
        )

@router.get("/{resume_id}/download")
@log_performance("download_resume")
async def download_resume(
    resume_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Download a resume file.
    
    Args:
        resume_id: ID of the resume to download
        db: Database session
        current_user: Authenticated user
        
    Returns:
        File response with the resume
        
    Raises:
        HTTPException: If resume not found or file missing
    """
    try:
        # Find the resume
        resume = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.id == resume_id,
                    UserResume.user_id == current_user.id,
                    UserResume.is_active == True
                )
            )
        ).first()
        
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
        
        # Check if file exists
        if not os.path.exists(resume.file_path):
            logger.error(
                f"Resume file missing: {resume.file_path}",
                extra={
                    "user_id": current_user.id,
                    "resume_id": resume_id,
                    "file_path": resume.file_path
                }
            )
            
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume file not found"
            )
        
        # Update download statistics
        resume.update_usage_stats(downloaded=True)
        db.add(resume)
        db.commit()
        
        # Log user action
        log_user_action(
            "resume_downloaded",
            user_id=current_user.id,
            resume_id=resume_id,
            filename=resume.filename
        )
        
        logger.info(
            f"Resume downloaded: {resume.filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "filename": resume.filename,
                "download_count": resume.download_count
            }
        )
        
        # Return file response
        return FileResponse(
            path=resume.file_path,
            filename=resume.filename,
            media_type=resume.content_type
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error downloading resume: {str(e)}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download resume"
        )

@router.get("/{resume_id}", response_model=UserResumeResponse)
@log_performance("get_resume_details")
async def get_resume_details(
    resume_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed information about a specific resume.
    
    Args:
        resume_id: ID of the resume
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Detailed resume information
    """
    try:
        # Find the resume
        resume = db.exec(
            select(UserResume).where(
                and_(
                    UserResume.id == resume_id,
                    UserResume.user_id == current_user.id
                )
            )
        ).first()
        
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
        
        logger.info(
            f"Resume details retrieved: {resume.filename}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "filename": resume.filename
            }
        )
        
        return UserResumeResponse(
            id=resume.id,
            filename=resume.filename,
            file_size_mb=resume.size_mb,
            content_type=resume.content_type,
            tags=resume.tags or [],
            description=resume.description,
            is_default=resume.is_default,
            is_active=resume.is_active,
            uploaded_at=resume.uploaded_at,
            updated_at=resume.updated_at,
            last_used_at=resume.last_used_at,
            application_count=resume.application_count,
            download_count=resume.download_count,
            skills_extracted=resume.skills_extracted or [],
            is_analyzed=resume.is_analyzed,
            file_extension=resume.file_extension
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrieving resume details: {str(e)}",
            extra={
                "user_id": current_user.id,
                "resume_id": resume_id,
                "error": str(e)
            },
            exc_info=True
        )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve resume details"
        )

# Export router
__all__ = ["router"] 