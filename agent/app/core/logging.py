"""
Logging configuration for Agent Microservice
"""

import sys
from pathlib import Path
from loguru import logger

from .config import get_settings


def setup_logging():
    """Configure logging for the application"""
    settings = get_settings()
    
    # Remove default handler
    logger.remove()
    
    # Console handler
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # File handler
    log_path = Path(settings.storage_path) / "logs" / settings.log_file
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.add(
        log_path,
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Error file handler
    error_log_path = log_path.parent / "error.log"
    logger.add(
        error_log_path,
        level="ERROR",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="5 MB",
        retention="60 days",
        backtrace=True,
        diagnose=True
    ) 