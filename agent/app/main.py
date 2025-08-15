"""
JobGenie Agent Service Main Application
FastAPI application with environment-based configuration for AI agents
"""

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn
import logging
import sys
import time
from contextlib import asynccontextmanager

# Import configuration and core modules
from app.core.config import settings
from app.services.llm_service import llm_service
from app.services.playwright_service import playwright_service, cleanup_playwright_service

# Import API routers
from app.api import resume, insights, jobs, chat

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Security
security = HTTPBearer() if settings.enable_api_auth else None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    # Initialize services
    try:
        # Initialize browser if needed
        if settings.enable_job_scraping:
            await playwright_service.start_browser()
            logger.info("Playwright browser initialized")
        
        # Test LLM connection
        if settings.openai_api_key:
            test_response = await llm_service.generate_response(
                [{"role": "user", "content": "Hello"}],
                "You are a helpful assistant. Respond with 'Hello, I am ready!'"
            )
            logger.info("LLM service initialized and tested")
        else:
            logger.warning("OpenAI API key not configured")
        
    except Exception as e:
        logger.error(f"Service initialization error: {e}")
        if settings.is_production:
            raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down agent service")
    await cleanup_playwright_service()

# Create FastAPI application with environment-based configuration
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered agent service for resume analysis, job search, and automation",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
    lifespan=lifespan,
)

# CORS Middleware (for development)
if settings.enable_cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.dev_cors_origins if settings.is_development else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# API Authentication dependency
async def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify API key authentication"""
    if not settings.enable_api_auth:
        return True
    
    if not credentials or credentials.credentials != settings.api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return True

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests"""
    start_time = time.time()
    
    # Log request
    if settings.enable_request_logging:
        logger.info(f"Request: {request.method} {request.url}")
    
    # Process request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    if settings.enable_request_logging:
        logger.info(f"Response: {response.status_code} in {process_time:.4f}s")
    
    # Add performance header
    response.headers["X-Process-Time"] = str(process_time)
    
    return response

# Health check endpoint
@app.get("/health", include_in_schema=settings.enable_docs)
async def health_check():
    """Agent service health check"""
    health_status = {
        "status": "healthy",
        "service": "JobGenie Agent",
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": time.time(),
    }
    
    # Check services
    services = {}
    
    # LLM service check
    try:
        if settings.openai_api_key:
            services["llm"] = "healthy"
        else:
            services["llm"] = "not_configured"
    except:
        services["llm"] = "unhealthy"
    
    # Browser service check
    try:
        if settings.enable_job_scraping:
            services["browser"] = "healthy" if playwright_service.browser else "not_started"
        else:
            services["browser"] = "disabled"
    except:
        services["browser"] = "unhealthy"
    
    # Configuration check
    services["configuration"] = "healthy"
    
    health_status["services"] = services
    
    # Determine overall status
    unhealthy_services = [k for k, v in services.items() if v == "unhealthy"]
    if unhealthy_services:
        health_status["status"] = "degraded"
        health_status["issues"] = unhealthy_services
        return JSONResponse(content=health_status, status_code=503)
    
    return health_status

# Status endpoint with detailed information
@app.get("/api/status", dependencies=[Depends(verify_api_key)] if settings.enable_api_auth else [])
async def detailed_status():
    """Detailed agent service status"""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "configuration": {
            "openai_configured": bool(settings.openai_api_key),
            "browser_enabled": settings.enable_job_scraping,
            "job_sites": settings.job_search_sites,
            "max_jobs_per_search": settings.max_jobs_per_search,
            "supported_formats": settings.supported_formats,
        },
        "capabilities": {
            "resume_analysis": True,
            "job_search": settings.enable_job_scraping,
            "cover_letter_generation": bool(settings.openai_api_key),
            "auto_apply": settings.enable_job_scraping,
            "chat_assistant": bool(settings.openai_api_key),
        },
    }

# Include API routers with authentication
api_dependencies = [Depends(verify_api_key)] if settings.enable_api_auth else []

app.include_router(
    resume.router, 
    prefix="/api/resume", 
    tags=["Resume"], 
    dependencies=api_dependencies
)
app.include_router(
    insights.router, 
    prefix="/api/insights", 
    tags=["Insights"], 
    dependencies=api_dependencies
)
app.include_router(
    jobs.router, 
    prefix="/api/jobs", 
    tags=["Jobs"], 
    dependencies=api_dependencies
)
app.include_router(
    chat.router, 
    prefix="/api/chat", 
    tags=["Chat"], 
    dependencies=api_dependencies
)
# Health check is already defined in main.py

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
    @app.get("/debug/config", include_in_schema=False)
    async def debug_configuration():
        """Debug endpoint to show configuration"""
        from app.services.llm_service import get_llm_config
        from app.services.playwright_service import get_playwright_config
        
        return {
            "app_name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "debug": settings.debug,
            "llm_config": get_llm_config(),
            "playwright_config": get_playwright_config(),
            "job_search_sites": settings.job_search_sites,
            "api_auth_enabled": settings.enable_api_auth,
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