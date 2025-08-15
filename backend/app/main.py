"""
JobGenie Backend Main Application
FastAPI application with environment-based configuration
"""

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn
import logging
import sys
from contextlib import asynccontextmanager

# Import configuration and core modules
from app.core.config import settings
from app.core.database import init_database, check_database_connection
from app.core.redis import redis_manager
from app.services.agent_client import agent_client, check_agent_health

# Import API routers
from app.api.v1 import auth, resume, chat, health
from app.api.v1 import resume_insights

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    # Initialize database
    if settings.auto_migrate:
        try:
            init_database()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            if settings.is_production:
                raise
    
    # Check database connection
    if not check_database_connection():
        logger.error("Database connection failed")
        if settings.is_production:
            raise Exception("Database connection required for production")
    
    # Check Redis connection
    if not redis_manager.check_connection():
        logger.error("Redis connection failed")
        if settings.is_production:
            raise Exception("Redis connection required for production")
    
    # Check Agent service
    agent_healthy = await check_agent_health()
    if not agent_healthy:
        logger.warning("Agent service not available")
        if settings.is_production:
            logger.error("Agent service required for production")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    redis_manager.close_connections()
    await agent_client.close()

# Create FastAPI application with environment-based configuration
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered job search and application platform",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted Host Middleware (for production)
if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure based on your domain
    )

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests"""
    start_time = time.time()
    
    # Log request
    if settings.debug:
        logger.debug(f"Request: {request.method} {request.url}")
    
    # Process request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    if settings.debug:
        logger.debug(f"Response: {response.status_code} in {process_time:.4f}s")
    
    # Add performance header
    response.headers["X-Process-Time"] = str(process_time)
    
    return response

# Health check endpoint
@app.get("/health", include_in_schema=settings.enable_docs)
async def health_check():
    """Application health check"""
    health_status = {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": time.time(),
    }
    
    # Check services
    services = {}
    
    # Database check
    services["database"] = "healthy" if check_database_connection() else "unhealthy"
    
    # Redis check
    services["redis"] = "healthy" if redis_manager.check_connection() else "unhealthy"
    
    # Agent service check
    try:
        await check_agent_health()
        services["agent"] = "healthy"
    except:
        services["agent"] = "unhealthy"
    
    health_status["services"] = services
    
    # Determine overall status
    if any(status == "unhealthy" for status in services.values()):
        health_status["status"] = "degraded"
        return JSONResponse(content=health_status, status_code=503)
    
    return health_status

# Include API routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(resume.router, prefix="/api/v1/resume", tags=["Resume"])
app.include_router(resume_insights.router, prefix="/api/v1", tags=["Resume Insights"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(health.router, prefix="/api/v1", tags=["Health"])

# Static files for uploads (if directory exists)
import os
if os.path.exists(settings.upload_dir):
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    if settings.debug:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "detail": str(exc),
                "type": type(exc).__name__,
            }
        )
    else:
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error"}
        )

# Development route for environment info
if settings.is_development:
    @app.get("/debug/env", include_in_schema=False)
    async def debug_environment():
        """Debug endpoint to show environment configuration"""
        return {
            "app_name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "debug": settings.debug,
            "database_url": settings.database_url.replace(settings.postgres_password, "***"),
            "redis_url": settings.redis_url,
            "agent_base_url": settings.agent_base_url,
            "cors_origins": settings.cors_origins,
            "upload_dir": settings.upload_dir,
            "max_file_size": settings.max_file_size,
        }

if __name__ == "__main__":
    # Run with uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
        reload=settings.debug,
        access_log=settings.debug,
    )

import time
