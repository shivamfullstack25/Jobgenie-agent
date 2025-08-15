"""
Export API Endpoints for JobGenie Backend.

This module provides comprehensive export functionality allowing users to
download their data in various formats (PDF, CSV, Excel) with advanced
filtering, customization options, and background processing.
"""

import asyncio
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from fastapi.responses import FileResponse, Response
from sqlmodel import Session, select, and_, or_

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.logging import get_logger, log_user_action, log_performance
from app.models.user import User
from app.models.exports import (
    ExportRequest, ExportType, ExportFormat, ExportStatus,
    ExportRequestCreate, ExportRequestResponse, ExportStatusResponse, ExportListResponse,
    JobMatchExportData, ApplicationLogExportData, ResumeExportData,
    JobMatchesFilter, ApplicationLogsFilter, PDFExportOptions, CSVExportOptions
)
from app.services.export_service import export_service, ExportError
from app.utils.retry import retry_async
from app.realtime.notifications import push_notification

logger = get_logger("jobgenie.api.exports")
router = APIRouter(prefix="/exports", tags=["Data Exports"])


@router.post("/request", response_model=ExportRequestResponse, status_code=status.HTTP_201_CREATED)
@log_performance("create_export_request")
async def create_export_request(
    request: ExportRequestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new export request for user data.
    
    Args:
        request: Export request configuration
        background_tasks: Background task processor
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Export request details with tracking ID
    """
    try:
        # Validate export request
        if request.export_type not in ExportType:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid export type: {request.export_type}"
            )
        
        if request.export_format not in ExportFormat:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid export format: {request.export_format}"
            )
        
        # Check for existing pending exports of the same type
        existing_export = db.exec(
            select(ExportRequest).where(
                and_(
                    ExportRequest.user_id == current_user.id,
                    ExportRequest.export_type == request.export_type,
                    ExportRequest.status.in_([ExportStatus.PENDING, ExportStatus.PROCESSING])
                )
            )
        ).first()
        
        if existing_export:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An export of type '{request.export_type}' is already in progress"
            )
        
        # Create export request record
        export_request = ExportRequest(
            user_id=current_user.id,
            export_type=request.export_type,
            export_format=request.export_format,
            filters=request.filters,
            options=request.options,
            status=ExportStatus.PENDING,
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        
        db.add(export_request)
        db.commit()
        db.refresh(export_request)
        
        # Schedule background processing
        background_tasks.add_task(
            process_export_request,
            export_request.id,
            current_user.id
        )
        
        # Log user action
        log_user_action(
            "export_requested",
            user_id=current_user.id,
            export_id=export_request.id,
            export_type=request.export_type.value,
            export_format=request.export_format.value
        )
        
        logger.info(
            f"Export request created: {export_request.id}",
            extra={
                "export_id": export_request.id,
                "user_id": current_user.id,
                "export_type": request.export_type.value,
                "export_format": request.export_format.value
            }
        )
        
        # Estimate completion time based on export type
        estimated_time = _estimate_completion_time(request.export_type, request.export_format)
        
        return ExportRequestResponse(
            id=export_request.id,
            export_type=export_request.export_type,
            export_format=export_request.export_format,
            status=export_request.status,
            requested_at=export_request.requested_at,
            estimated_completion_time=estimated_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error creating export request: {str(e)}",
            extra={
                "user_id": current_user.id,
                "export_type": request.export_type.value,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create export request"
        )


@router.get("/", response_model=ExportListResponse)
@log_performance("get_user_exports")
async def get_user_exports(
    status_filter: Optional[ExportStatus] = Query(None, description="Filter by export status"),
    export_type_filter: Optional[ExportType] = Query(None, description="Filter by export type"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of exports to return"),
    offset: int = Query(0, ge=0, description="Number of exports to skip"),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get user's export history with optional filtering.
    
    Args:
        status_filter: Filter by export status
        export_type_filter: Filter by export type
        limit: Maximum number of results
        offset: Number of results to skip
        db: Database session
        current_user: Authenticated user
        
    Returns:
        List of user's exports with metadata
    """
    try:
        # Build query
        query = select(ExportRequest).where(ExportRequest.user_id == current_user.id)
        
        if status_filter:
            query = query.where(ExportRequest.status == status_filter)
        
        if export_type_filter:
            query = query.where(ExportRequest.export_type == export_type_filter)
        
        # Order by most recent first
        query = query.order_by(ExportRequest.requested_at.desc())
        
        # Apply pagination
        query = query.offset(offset).limit(limit)
        
        # Execute query
        exports = db.exec(query).all()
        
        # Count totals for summary
        total_count = db.exec(
            select(ExportRequest).where(ExportRequest.user_id == current_user.id)
        ).all()
        
        active_exports = sum(1 for exp in total_count if exp.status in [ExportStatus.PENDING, ExportStatus.PROCESSING])
        completed_exports = sum(1 for exp in total_count if exp.status == ExportStatus.COMPLETED)
        failed_exports = sum(1 for exp in total_count if exp.status == ExportStatus.FAILED)
        
        # Convert to response format
        export_responses = []
        for export in exports:
            export_responses.append(ExportStatusResponse(
                id=export.id,
                export_type=export.export_type,
                export_format=export.export_format,
                status=export.status,
                requested_at=export.requested_at,
                started_at=export.started_at,
                completed_at=export.completed_at,
                expires_at=export.expires_at,
                filename=export.filename,
                file_size=export.file_size,
                download_url=export.download_url,
                record_count=export.record_count,
                processing_time_seconds=export.processing_time_seconds,
                error_message=export.error_message,
                filters=export.filters,
                options=export.options
            ))
        
        logger.info(
            f"Retrieved {len(exports)} exports for user",
            extra={
                "user_id": current_user.id,
                "export_count": len(exports),
                "status_filter": status_filter.value if status_filter else None,
                "type_filter": export_type_filter.value if export_type_filter else None
            }
        )
        
        return ExportListResponse(
            exports=export_responses,
            total_count=len(total_count),
            active_exports=active_exports,
            completed_exports=completed_exports,
            failed_exports=failed_exports
        )
        
    except Exception as e:
        logger.error(
            f"Error retrieving user exports: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve exports"
        )


@router.get("/{export_id}/status", response_model=ExportStatusResponse)
@log_performance("get_export_status")
async def get_export_status(
    export_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get the status of a specific export request.
    
    Args:
        export_id: ID of the export request
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Export status and metadata
    """
    try:
        # Find the export request
        export_request = db.exec(
            select(ExportRequest).where(
                and_(
                    ExportRequest.id == export_id,
                    ExportRequest.user_id == current_user.id
                )
            )
        ).first()
        
        if not export_request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Export request not found"
            )
        
        return ExportStatusResponse(
            id=export_request.id,
            export_type=export_request.export_type,
            export_format=export_request.export_format,
            status=export_request.status,
            requested_at=export_request.requested_at,
            started_at=export_request.started_at,
            completed_at=export_request.completed_at,
            expires_at=export_request.expires_at,
            filename=export_request.filename,
            file_size=export_request.file_size,
            download_url=export_request.download_url,
            record_count=export_request.record_count,
            processing_time_seconds=export_request.processing_time_seconds,
            error_message=export_request.error_message,
            filters=export_request.filters,
            options=export_request.options
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting export status: {str(e)}",
            extra={
                "export_id": export_id,
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get export status"
        )


@router.get("/{export_id}/download")
@log_performance("download_export")
async def download_export(
    export_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Download a completed export file.
    
    Args:
        export_id: ID of the export request
        db: Database session
        current_user: Authenticated user
        
    Returns:
        File download response
    """
    try:
        # Find the export request
        export_request = db.exec(
            select(ExportRequest).where(
                and_(
                    ExportRequest.id == export_id,
                    ExportRequest.user_id == current_user.id
                )
            )
        ).first()
        
        if not export_request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Export request not found"
            )
        
        if export_request.status != ExportStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Export is not completed. Current status: {export_request.status.value}"
            )
        
        if not export_request.file_path or not os.path.exists(export_request.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Export file not found or has expired"
            )
        
        # Check if export has expired
        if export_request.expires_at and datetime.utcnow() > export_request.expires_at:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Export file has expired"
            )
        
        # Update download timestamp
        export_request.downloaded_at = datetime.utcnow()
        db.add(export_request)
        db.commit()
        
        # Log download
        log_user_action(
            "export_downloaded",
            user_id=current_user.id,
            export_id=export_id,
            filename=export_request.filename
        )
        
        logger.info(
            f"Export downloaded: {export_request.filename}",
            extra={
                "export_id": export_id,
                "user_id": current_user.id,
                "filename": export_request.filename,
                "file_size": export_request.file_size
            }
        )
        
        # Return file response
        media_type_map = {
            ExportFormat.PDF: "application/pdf",
            ExportFormat.CSV: "text/csv",
            ExportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ExportFormat.JSON: "application/json"
        }
        
        return FileResponse(
            path=export_request.file_path,
            filename=export_request.filename,
            media_type=media_type_map.get(export_request.export_format, "application/octet-stream")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error downloading export: {str(e)}",
            extra={
                "export_id": export_id,
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download export"
        )


@router.delete("/{export_id}")
@log_performance("delete_export")
async def delete_export(
    export_id: str,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Delete an export request and its associated file.
    
    Args:
        export_id: ID of the export request
        db: Database session
        current_user: Authenticated user
        
    Returns:
        Success message
    """
    try:
        # Find the export request
        export_request = db.exec(
            select(ExportRequest).where(
                and_(
                    ExportRequest.id == export_id,
                    ExportRequest.user_id == current_user.id
                )
            )
        ).first()
        
        if not export_request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Export request not found"
            )
        
        # Delete physical file if it exists
        if export_request.file_path and os.path.exists(export_request.file_path):
            try:
                os.remove(export_request.file_path)
            except OSError as e:
                logger.warning(f"Failed to delete export file: {e}")
        
        # Delete database record
        db.delete(export_request)
        db.commit()
        
        # Log deletion
        log_user_action(
            "export_deleted",
            user_id=current_user.id,
            export_id=export_id,
            export_type=export_request.export_type.value
        )
        
        logger.info(
            f"Export deleted: {export_id}",
            extra={
                "export_id": export_id,
                "user_id": current_user.id,
                "export_type": export_request.export_type.value
            }
        )
        
        return {"message": "Export deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error deleting export: {str(e)}",
            extra={
                "export_id": export_id,
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete export"
        )


# Legacy endpoints for direct export (immediate download)
@router.get("/job-matches/csv")
@log_performance("export_job_matches_csv")
async def export_job_matches_csv(
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum match score"),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Legacy endpoint: Export job matches as CSV (immediate download).
    
    This endpoint provides immediate CSV download for backwards compatibility.
    For production use, prefer the async export request system.
    """
    try:
        # Get job matches data
        job_matches = await _fetch_job_matches_data(
            current_user.id, 
            date_from, 
            date_to, 
            platform, 
            min_score,
            db
        )
        
        if not job_matches:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No job matches found for the specified criteria"
            )
        
        # Generate CSV in memory
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            "Job Title", "Company", "Location", "Platform", "Match Score (%)",
            "Applied", "Job URL", "Salary Range", "Job Type", "Remote", "Posted Date"
        ])
        
        # Write data
        for job in job_matches:
            writer.writerow([
                job.job_title,
                job.company,
                job.location,
                job.platform,
                job.match_score if job.match_score is not None else "",
                "Yes" if job.applied else "No",
                job.job_url,
                job.salary_range or "",
                job.job_type or "",
                "Yes" if job.remote else "No",
                job.posted_date or ""
            ])
        
        # Log action
        log_user_action(
            "job_matches_csv_exported",
            user_id=current_user.id,
            record_count=len(job_matches)
        )
        
        # Return CSV response
        csv_content = output.getvalue()
        filename = f"jobgenie_job_matches_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error exporting job matches CSV: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export job matches"
        )


@router.get("/application-logs/pdf")
@log_performance("export_application_logs_pdf")
async def export_application_logs_pdf(
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    status_filter: Optional[str] = Query(None, description="Filter by application status"),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Legacy endpoint: Export application logs as PDF (immediate download).
    
    This endpoint provides immediate PDF download for backwards compatibility.
    For production use, prefer the async export request system.
    """
    try:
        # Get application logs data
        application_logs = await _fetch_application_logs_data(
            current_user.id,
            date_from,
            date_to, 
            platform,
            status_filter,
            db
        )
        
        if not application_logs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No application logs found for the specified criteria"
            )
        
        # Generate PDF in memory
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            # Generate PDF using export service
            await export_service._generate_pdf(
                ExportType.APPLICATION_LOGS,
                application_logs,
                temp_path,
                {"template": "professional", "include_cover_page": True}
            )
            
            # Log action
            log_user_action(
                "application_logs_pdf_exported",
                user_id=current_user.id,
                record_count=len(application_logs)
            )
            
            filename = f"jobgenie_application_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            return FileResponse(
                path=temp_path,
                filename=filename,
                media_type="application/pdf"
            )
            
        finally:
            # Clean up temp file after response
            if os.path.exists(temp_path):
                os.remove(temp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error exporting application logs PDF: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e)
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export application logs"
        )


# Background task functions
async def process_export_request(export_id: str, user_id: str):
    """
    Background task to process export requests.
    
    Args:
        export_id: ID of the export request
        user_id: ID of the user who requested the export
    """
    from app.core.database import get_session
    
    db = next(get_session())
    
    try:
        # Get export request
        export_request = db.exec(
            select(ExportRequest).where(ExportRequest.id == export_id)
        ).first()
        
        if not export_request:
            logger.error(f"Export request not found: {export_id}")
            return
        
        # Update status to processing
        export_request.status = ExportStatus.PROCESSING
        export_request.started_at = datetime.utcnow()
        db.add(export_request)
        db.commit()
        
        start_time = datetime.utcnow()
        
        # Fetch data based on export type
        if export_request.export_type == ExportType.JOB_MATCHES:
            data = await _fetch_job_matches_data_for_export(user_id, export_request.filters, db)
        elif export_request.export_type == ExportType.APPLICATION_LOGS:
            data = await _fetch_application_logs_data_for_export(user_id, export_request.filters, db)
        else:
            raise ExportError(f"Unsupported export type: {export_request.export_type}")
        
        # Generate export file
        export_result = await export_service.generate_export(
            export_request.export_type,
            export_request.export_format,
            data,
            user_id,
            export_request.options
        )
        
        # Update export request with results
        export_request.status = ExportStatus.COMPLETED
        export_request.completed_at = datetime.utcnow()
        export_request.filename = export_result["filename"]
        export_request.file_path = export_result["file_path"]
        export_request.file_size = export_result["file_size"]
        export_request.record_count = export_result["record_count"]
        export_request.processing_time_seconds = (datetime.utcnow() - start_time).total_seconds()
        export_request.download_url = export_service.get_file_download_url(export_result["file_path"])
        export_request.expires_at = export_result["expires_at"]
        
        db.add(export_request)
        db.commit()
        
        # Send notification
        await push_notification(user_id, {
            "type": "export_completed",
            "title": "Export Ready",
            "message": f"Your {export_request.export_type.value.replace('_', ' ')} export is ready for download",
            "export_id": export_id,
            "download_url": export_request.download_url
        })
        
        logger.info(
            f"Export completed successfully: {export_id}",
            extra={
                "export_id": export_id,
                "user_id": user_id,
                "export_type": export_request.export_type.value,
                "record_count": export_request.record_count,
                "processing_time": export_request.processing_time_seconds
            }
        )
        
    except Exception as e:
        # Update export request with error
        export_request.status = ExportStatus.FAILED
        export_request.completed_at = datetime.utcnow()
        export_request.error_message = str(e)
        export_request.processing_time_seconds = (datetime.utcnow() - start_time).total_seconds()
        
        db.add(export_request)
        db.commit()
        
        # Send error notification
        await push_notification(user_id, {
            "type": "export_failed",
            "title": "Export Failed",
            "message": f"Your {export_request.export_type.value.replace('_', ' ')} export failed. Please try again.",
            "export_id": export_id,
            "error": str(e)
        })
        
        logger.error(
            f"Export failed: {export_id}",
            extra={
                "export_id": export_id,
                "user_id": user_id,
                "error": str(e)
            },
            exc_info=True
        )
    
    finally:
        db.close()


# Helper functions
def _estimate_completion_time(export_type: ExportType, export_format: ExportFormat) -> int:
    """Estimate completion time in seconds based on export type and format."""
    base_times = {
        ExportType.JOB_MATCHES: 15,
        ExportType.APPLICATION_LOGS: 20,
        ExportType.RESUMES_DATA: 10,
        ExportType.ANALYTICS_REPORT: 30
    }
    
    format_multipliers = {
        ExportFormat.CSV: 1.0,
        ExportFormat.PDF: 2.0,
        ExportFormat.EXCEL: 1.5,
        ExportFormat.JSON: 0.8
    }
    
    base_time = base_times.get(export_type, 20)
    multiplier = format_multipliers.get(export_format, 1.0)
    
    return int(base_time * multiplier)


async def _fetch_job_matches_data(
    user_id: str,
    date_from: Optional[str],
    date_to: Optional[str], 
    platform: Optional[str],
    min_score: Optional[float],
    db: Session
) -> List[JobMatchExportData]:
    """Fetch job matches data for export."""
    # This is a simplified implementation
    # In production, this would query actual job matches from database
    
    # Mock data for demonstration
    sample_jobs = [
        JobMatchExportData(
            job_title="Senior Python Developer",
            company="TechCorp Inc",
            location="San Francisco, CA",
            platform="linkedin",
            match_score=85.5,
            job_url="https://linkedin.com/jobs/view/123456",
            description="Looking for experienced Python developer...",
            requirements=["Python", "FastAPI", "PostgreSQL"],
            salary_range="$120k-160k",
            job_type="full-time",
            remote=True,
            posted_date="2024-01-15",
            applied=True,
            application_date=datetime.utcnow() - timedelta(days=5),
            application_status="applied",
            scraped_at=datetime.utcnow() - timedelta(days=3)
        ),
        JobMatchExportData(
            job_title="Full Stack Engineer",
            company="StartupXYZ",
            location="Austin, TX",
            platform="indeed",
            match_score=78.2,
            job_url="https://indeed.com/viewjob?jk=abc123",
            description="Join our growing team...",
            requirements=["JavaScript", "React", "Node.js"],
            salary_range="$90k-120k",
            job_type="full-time",
            remote=False,
            posted_date="2024-01-14",
            applied=False,
            scraped_at=datetime.utcnow() - timedelta(days=2)
        )
    ]
    
    # Apply filters
    filtered_jobs = sample_jobs
    
    if platform:
        filtered_jobs = [job for job in filtered_jobs if job.platform == platform]
    
    if min_score:
        filtered_jobs = [job for job in filtered_jobs if job.match_score and job.match_score >= min_score]
    
    return filtered_jobs


async def _fetch_application_logs_data(
    user_id: str,
    date_from: Optional[str],
    date_to: Optional[str],
    platform: Optional[str],
    status_filter: Optional[str],
    db: Session
) -> List[ApplicationLogExportData]:
    """Fetch application logs data for export."""
    # Mock data for demonstration
    sample_logs = [
        ApplicationLogExportData(
            job_title="Senior Python Developer",
            company="TechCorp Inc",
            platform="linkedin",
            job_url="https://linkedin.com/jobs/view/123456",
            status="applied",
            applied_at=datetime.utcnow() - timedelta(days=5),
            application_id="app_123456",
            cover_letter_used=True,
            resume_used="software_engineer_resume.pdf",
            response_time_seconds=45.2,
            session_id="session_abc123"
        ),
        ApplicationLogExportData(
            job_title="Data Scientist",
            company="DataFlow Analytics",
            platform="indeed",
            job_url="https://indeed.com/viewjob?jk=def456",
            status="failed",
            applied_at=datetime.utcnow() - timedelta(days=3),
            error_message="Application form submission failed",
            cover_letter_used=False,
            resume_used="data_scientist_resume.pdf",
            response_time_seconds=12.8,
            session_id="session_def456"
        )
    ]
    
    # Apply filters
    filtered_logs = sample_logs
    
    if platform:
        filtered_logs = [log for log in filtered_logs if log.platform == platform]
    
    if status_filter:
        filtered_logs = [log for log in filtered_logs if log.status == status_filter]
    
    return filtered_logs


async def _fetch_job_matches_data_for_export(
    user_id: str,
    filters: Optional[Dict[str, Any]],
    db: Session
) -> List[JobMatchExportData]:
    """Fetch job matches data for background export processing."""
    # Apply filters from export request
    return await _fetch_job_matches_data(
        user_id,
        filters.get("date_from") if filters else None,
        filters.get("date_to") if filters else None,
        filters.get("platform") if filters else None,
        filters.get("min_score") if filters else None,
        db
    )


async def _fetch_application_logs_data_for_export(
    user_id: str,
    filters: Optional[Dict[str, Any]],
    db: Session
) -> List[ApplicationLogExportData]:
    """Fetch application logs data for background export processing."""
    # Apply filters from export request
    return await _fetch_application_logs_data(
        user_id,
        filters.get("date_from") if filters else None,
        filters.get("date_to") if filters else None,
        filters.get("platform") if filters else None,
        filters.get("status") if filters else None,
        db
    )


# Export router
__all__ = ["router"] 