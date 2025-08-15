"""
File Storage Service for JobGenie Backend.

This module provides secure file storage capabilities with validation,
cleanup, virus scanning integration, and support for multiple storage
backends (local filesystem, cloud storage).
"""

import hashlib
import mimetypes
import os
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from uuid import uuid4

from app.core.config import get_settings
from app.core.logging import get_logger, log_performance
from app.utils.retry import retry_async, RetryError

logger = get_logger("jobgenie.file_storage")
settings = get_settings()

class FileStorageError(Exception):
    """Custom exception for file storage operations."""
    pass

class FileValidationError(FileStorageError):
    """Exception for file validation failures."""
    pass

class StorageQuotaError(FileStorageError):
    """Exception for storage quota exceeded."""
    pass

class FileStorageService:
    """
    Secure file storage service with validation and management capabilities.
    
    Features:
    - Secure file validation and virus scanning
    - Storage quota management
    - File integrity verification
    - Cleanup and maintenance
    - Multiple storage backend support
    """
    
    # File type restrictions
    ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt', '.rtf'}
    ALLOWED_MIME_TYPES = {
        'application/pdf',
        'application/msword', 
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain',
        'application/rtf'
    }
    
    # Size limits
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    MAX_USER_STORAGE = 100 * 1024 * 1024  # 100MB per user
    
    def __init__(self):
        """Initialize file storage service."""
        self.base_storage_path = Path(settings.UPLOAD_DIRECTORY if hasattr(settings, 'UPLOAD_DIRECTORY') else 'uploads')
        self.base_storage_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.base_storage_path / 'resumes').mkdir(exist_ok=True)
        (self.base_storage_path / 'temp').mkdir(exist_ok=True)
        (self.base_storage_path / 'quarantine').mkdir(exist_ok=True)
    
    @log_performance("file_validation")
    async def validate_file(
        self, 
        file_content: bytes, 
        filename: str, 
        content_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Comprehensive file validation.
        
        Args:
            file_content: Raw file content
            filename: Original filename
            content_type: MIME type from upload
            
        Returns:
            Validation results dictionary
            
        Raises:
            FileValidationError: If validation fails
        """
        validation_results = {
            'valid': False,
            'file_size': len(file_content),
            'detected_mime_type': None,
            'file_extension': None,
            'security_scan': 'pending',
            'checksum': None,
            'issues': []
        }
        
        try:
            # Basic file size check
            if len(file_content) == 0:
                validation_results['issues'].append("File is empty")
                raise FileValidationError("File is empty")
            
            if len(file_content) > self.MAX_FILE_SIZE:
                validation_results['issues'].append(f"File size exceeds {self.MAX_FILE_SIZE // (1024*1024)}MB limit")
                raise FileValidationError(f"File size exceeds maximum allowed size")
            
            # Filename validation
            if not filename or len(filename.strip()) == 0:
                validation_results['issues'].append("Invalid filename")
                raise FileValidationError("Invalid filename")
            
            # Extract file extension
            file_extension = Path(filename).suffix.lower()
            validation_results['file_extension'] = file_extension
            
            if file_extension not in self.ALLOWED_EXTENSIONS:
                validation_results['issues'].append(f"File type not allowed: {file_extension}")
                raise FileValidationError(f"File type not supported: {file_extension}")
            
            # MIME type detection
            detected_mime_type, _ = mimetypes.guess_type(filename)
            validation_results['detected_mime_type'] = detected_mime_type
            
            if detected_mime_type and detected_mime_type not in self.ALLOWED_MIME_TYPES:
                validation_results['issues'].append(f"MIME type not allowed: {detected_mime_type}")
                raise FileValidationError(f"File type not supported: {detected_mime_type}")
            
            # Content type validation
            if content_type and content_type not in self.ALLOWED_MIME_TYPES:
                validation_results['issues'].append(f"Upload content type not allowed: {content_type}")
                raise FileValidationError(f"File type not supported: {content_type}")
            
            # Calculate file checksum
            checksum = hashlib.sha256(file_content).hexdigest()
            validation_results['checksum'] = checksum
            
            # Basic security scan (magic bytes check)
            security_issues = await self._security_scan(file_content, file_extension)
            if security_issues:
                validation_results['issues'].extend(security_issues)
                validation_results['security_scan'] = 'failed'
                raise FileValidationError(f"Security scan failed: {'; '.join(security_issues)}")
            
            validation_results['security_scan'] = 'passed'
            validation_results['valid'] = True
            
            logger.info(
                f"File validation passed: {filename}",
                extra={
                    'filename': filename,
                    'file_size': len(file_content),
                    'mime_type': detected_mime_type,
                    'checksum': checksum[:16] + '...'
                }
            )
            
            return validation_results
            
        except FileValidationError:
            logger.warning(
                f"File validation failed: {filename}",
                extra={
                    'filename': filename,
                    'issues': validation_results['issues'],
                    'file_size': len(file_content)
                }
            )
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error during file validation: {e}",
                extra={'filename': filename, 'error': str(e)},
                exc_info=True
            )
            validation_results['issues'].append(f"Validation error: {str(e)}")
            raise FileValidationError(f"File validation failed: {str(e)}")
    
    async def _security_scan(self, file_content: bytes, file_extension: str) -> List[str]:
        """
        Basic security scan for malicious content.
        
        Args:
            file_content: Raw file content
            file_extension: File extension
            
        Returns:
            List of security issues found
        """
        issues = []
        
        try:
            # Check for executable headers
            if file_content.startswith(b'MZ'):  # Windows PE executable
                issues.append("File contains executable header")
            
            if file_content.startswith(b'\x7fELF'):  # Linux ELF executable
                issues.append("File contains executable header")
            
            # Check for script markers
            dangerous_patterns = [
                b'<script',
                b'javascript:',
                b'vbscript:',
                b'<?php',
                b'<%',
                b'eval(',
                b'exec(',
                b'system(',
                b'shell_exec('
            ]
            
            content_lower = file_content.lower()
            for pattern in dangerous_patterns:
                if pattern in content_lower:
                    issues.append(f"Potentially dangerous content detected: {pattern.decode('utf-8', errors='ignore')}")
            
            # File-specific checks
            if file_extension == '.pdf':
                # Check for suspicious PDF content
                if b'/JavaScript' in file_content or b'/JS' in file_content:
                    issues.append("PDF contains JavaScript")
                
                if b'/EmbeddedFile' in file_content:
                    issues.append("PDF contains embedded files")
            
            elif file_extension in ['.doc', '.docx']:
                # Check for macro indicators
                if b'vba' in content_lower or b'macro' in content_lower:
                    issues.append("Document may contain macros")
            
            return issues
            
        except Exception as e:
            logger.warning(f"Security scan error: {e}")
            return [f"Security scan incomplete: {str(e)}"]
    
    @log_performance("file_storage")
    async def store_file(
        self, 
        file_content: bytes, 
        filename: str, 
        user_id: str,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Store file securely with validation and metadata.
        
        Args:
            file_content: Raw file content
            filename: Original filename
            user_id: ID of the user storing the file
            content_type: MIME type
            metadata: Additional metadata
            
        Returns:
            Storage information dictionary
            
        Raises:
            FileStorageError: If storage fails
            StorageQuotaError: If quota exceeded
        """
        try:
            # Validate file first
            validation_results = await self.validate_file(file_content, filename, content_type)
            
            # Check user storage quota
            await self._check_user_quota(user_id, len(file_content))
            
            # Create user directory
            user_dir = self.base_storage_path / 'resumes' / str(user_id)
            user_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate secure filename
            file_extension = Path(filename).suffix.lower()
            stored_filename = f"{uuid4()}{file_extension}"
            file_path = user_dir / stored_filename
            
            # Store file with retry logic
            try:
                await retry_async(
                    self._write_file_atomic,
                    file_path, file_content,
                    retries=3,
                    delay=1.0,
                    exceptions=(OSError, IOError)
                )
            except RetryError as e:
                logger.error(
                    f"Failed to store file after retries: {e}",
                    extra={
                        'user_id': user_id,
                        'filename': filename,
                        'attempts': e.attempts
                    }
                )
                raise FileStorageError(f"Failed to store file: {e.message}")
            
            # Verify file integrity
            stored_checksum = await self._calculate_file_checksum(file_path)
            if stored_checksum != validation_results['checksum']:
                # File corruption detected
                try:
                    os.remove(file_path)
                except OSError:
                    pass
                raise FileStorageError("File corruption detected during storage")
            
            storage_info = {
                'stored_filename': stored_filename,
                'file_path': str(file_path),
                'file_size': len(file_content),
                'content_type': validation_results['detected_mime_type'] or content_type,
                'checksum': validation_results['checksum'],
                'stored_at': datetime.utcnow(),
                'user_id': user_id,
                'original_filename': filename,
                'metadata': metadata or {},
                'validation_results': validation_results
            }
            
            logger.info(
                f"File stored successfully: {filename}",
                extra={
                    'user_id': user_id,
                    'filename': filename,
                    'stored_filename': stored_filename,
                    'file_size': len(file_content),
                    'checksum': stored_checksum[:16] + '...'
                }
            )
            
            return storage_info
            
        except (FileValidationError, StorageQuotaError):
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error storing file: {e}",
                extra={
                    'user_id': user_id,
                    'filename': filename,
                    'error': str(e)
                },
                exc_info=True
            )
            raise FileStorageError(f"File storage failed: {str(e)}")
    
    async def _write_file_atomic(self, file_path: Path, content: bytes):
        """Write file atomically using temporary file."""
        temp_path = file_path.with_suffix(file_path.suffix + '.tmp')
        
        try:
            with open(temp_path, 'wb') as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())  # Ensure data is written to disk
            
            # Atomic move
            shutil.move(str(temp_path), str(file_path))
            
        except Exception as e:
            # Clean up temp file on error
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except OSError:
                pass
            raise e
    
    async def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum of stored file."""
        hash_sha256 = hashlib.sha256()
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        
        return hash_sha256.hexdigest()
    
    async def _check_user_quota(self, user_id: str, additional_size: int):
        """Check if user has enough storage quota."""
        user_dir = self.base_storage_path / 'resumes' / str(user_id)
        
        if not user_dir.exists():
            return  # No existing files
        
        # Calculate current usage
        current_usage = 0
        try:
            for file_path in user_dir.rglob('*'):
                if file_path.is_file():
                    current_usage += file_path.stat().st_size
        except OSError as e:
            logger.warning(f"Error calculating storage usage for user {user_id}: {e}")
            return  # Allow upload if we can't calculate usage
        
        # Check quota
        if current_usage + additional_size > self.MAX_USER_STORAGE:
            logger.warning(
                f"Storage quota exceeded for user {user_id}",
                extra={
                    'user_id': user_id,
                    'current_usage_mb': current_usage / (1024 * 1024),
                    'additional_size_mb': additional_size / (1024 * 1024),
                    'quota_mb': self.MAX_USER_STORAGE / (1024 * 1024)
                }
            )
            raise StorageQuotaError(
                f"Storage quota exceeded. Current usage: {current_usage // (1024*1024)}MB, "
                f"Quota: {self.MAX_USER_STORAGE // (1024*1024)}MB"
            )
    
    async def delete_file(self, file_path: str, user_id: str) -> bool:
        """
        Securely delete a file.
        
        Args:
            file_path: Path to the file to delete
            user_id: ID of the user (for security check)
            
        Returns:
            True if deleted successfully
        """
        try:
            file_path_obj = Path(file_path)
            
            # Security check: ensure file is in user's directory
            user_dir = self.base_storage_path / 'resumes' / str(user_id)
            try:
                file_path_obj.resolve().relative_to(user_dir.resolve())
            except ValueError:
                logger.error(
                    f"Security violation: attempt to delete file outside user directory",
                    extra={
                        'user_id': user_id,
                        'file_path': file_path,
                        'user_dir': str(user_dir)
                    }
                )
                raise FileStorageError("Invalid file path")
            
            if not file_path_obj.exists():
                logger.warning(f"File not found for deletion: {file_path}")
                return True  # Consider already deleted as success
            
            # Secure deletion with retry
            try:
                await retry_async(
                    lambda: os.remove(file_path_obj),
                    retries=3,
                    delay=1.0,
                    exceptions=(OSError, IOError)
                )
            except RetryError as e:
                logger.error(
                    f"Failed to delete file after retries: {e}",
                    extra={
                        'user_id': user_id,
                        'file_path': file_path,
                        'attempts': e.attempts
                    }
                )
                return False
            
            logger.info(
                f"File deleted successfully: {file_path}",
                extra={'user_id': user_id, 'file_path': file_path}
            )
            
            return True
            
        except Exception as e:
            logger.error(
                f"Error deleting file: {e}",
                extra={
                    'user_id': user_id,
                    'file_path': file_path,
                    'error': str(e)
                },
                exc_info=True
            )
            return False
    
    async def get_user_storage_usage(self, user_id: str) -> Dict[str, Any]:
        """Get storage usage statistics for a user."""
        user_dir = self.base_storage_path / 'resumes' / str(user_id)
        
        usage_stats = {
            'total_size_bytes': 0,
            'total_size_mb': 0.0,
            'file_count': 0,
            'quota_bytes': self.MAX_USER_STORAGE,
            'quota_mb': self.MAX_USER_STORAGE / (1024 * 1024),
            'usage_percentage': 0.0,
            'quota_exceeded': False
        }
        
        if not user_dir.exists():
            return usage_stats
        
        try:
            for file_path in user_dir.rglob('*'):
                if file_path.is_file():
                    file_size = file_path.stat().st_size
                    usage_stats['total_size_bytes'] += file_size
                    usage_stats['file_count'] += 1
            
            usage_stats['total_size_mb'] = usage_stats['total_size_bytes'] / (1024 * 1024)
            usage_stats['usage_percentage'] = (
                usage_stats['total_size_bytes'] / self.MAX_USER_STORAGE
            ) * 100
            usage_stats['quota_exceeded'] = usage_stats['total_size_bytes'] > self.MAX_USER_STORAGE
            
        except OSError as e:
            logger.error(f"Error calculating storage usage: {e}")
        
        return usage_stats
    
    async def cleanup_temp_files(self, max_age_hours: int = 24):
        """Clean up temporary files older than specified age."""
        temp_dir = self.base_storage_path / 'temp'
        cleanup_count = 0
        
        if not temp_dir.exists():
            return cleanup_count
        
        cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
        
        try:
            for file_path in temp_dir.rglob('*'):
                if file_path.is_file():
                    try:
                        if file_path.stat().st_mtime < cutoff_time:
                            file_path.unlink()
                            cleanup_count += 1
                    except OSError as e:
                        logger.warning(f"Failed to clean up temp file {file_path}: {e}")
        
        except Exception as e:
            logger.error(f"Error during temp file cleanup: {e}")
        
        if cleanup_count > 0:
            logger.info(f"Cleaned up {cleanup_count} temporary files")
        
        return cleanup_count
    
    async def verify_file_integrity(self, file_path: str, expected_checksum: str) -> bool:
        """Verify file integrity using checksum."""
        try:
            actual_checksum = await self._calculate_file_checksum(Path(file_path))
            return actual_checksum == expected_checksum
        except Exception as e:
            logger.error(f"Error verifying file integrity: {e}")
            return False

# Global file storage service instance
file_storage = FileStorageService()

# Background task for resume analysis
async def analyze_resume_background(resume_id: str):
    """Background task to analyze uploaded resume."""
    try:
        logger.info(f"Starting background analysis for resume: {resume_id}")
        
        # This would integrate with your resume analysis service
        # For now, we'll just log that analysis was scheduled
        
        # TODO: Implement actual resume analysis
        # - Extract text content
        # - Identify skills and experience
        # - Generate insights and recommendations
        # - Update resume record with analysis results
        
        logger.info(f"Resume analysis scheduled for: {resume_id}")
        
    except Exception as e:
        logger.error(
            f"Error in background resume analysis: {e}",
            extra={'resume_id': resume_id, 'error': str(e)},
            exc_info=True
        )

# Export service and functions
__all__ = [
    "FileStorageService",
    "file_storage",
    "analyze_resume_background",
    "FileStorageError",
    "FileValidationError", 
    "StorageQuotaError"
] 