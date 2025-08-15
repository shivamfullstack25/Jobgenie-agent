"""
Agent Service Configuration Management
Centralized configuration using environment variables with python-dotenv
"""

import os
from functools import lru_cache
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import validator
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    """Agent settings loaded from environment variables"""
    
    # ===================================================================
    # Application Settings
    # ===================================================================
    app_name: str = "JobGenie Agent"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 9000
    log_level: str = "info"
    
    # ===================================================================
    # OpenAI Configuration (REQUIRED)
    # ===================================================================
    openai_api_key: str
    openai_model: str = "gpt-4"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 2048
    openai_timeout: int = 60
    
    # ===================================================================
    # Backend Integration (REQUIRED)
    # ===================================================================
    backend_base_url: str
    backend_api_key: str
    backend_timeout: int = 60
    
    # ===================================================================
    # Playwright Configuration
    # ===================================================================
    playwright_headless: bool = True
    playwright_timeout: int = 30000
    playwright_wait_for_element: int = 5000
    playwright_viewport_width: int = 1920
    playwright_viewport_height: int = 1080
    playwright_user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    playwright_download_dir: str = "/app/storage/downloads"
    playwright_tracing: bool = False
    playwright_screenshots: bool = False
    playwright_videos: bool = False
    enable_screenshots: bool = False
    enable_videos: bool = False
    screenshot_dir: str = "/app/storage/screenshots"
    video_dir: str = "/app/storage/videos"
    browser_type: str = "chromium"
    viewport_width: int = 1920
    viewport_height: int = 1080
    temp_dir: str = "/app/storage/temp"
    langchain_verbose: bool = False
    langchain_max_retries: int = 3
    anthropic_api_key: str = ""
    google_ai_api_key: str = ""
    
    # ===================================================================
    # CrewAI Configuration
    # ===================================================================
    crew_max_agents: int = 5
    crew_execution_timeout: int = 3600
    crew_memory_enabled: bool = True
    crew_verbose: bool = False
    
    # ===================================================================
    # Redis Configuration (WITH FALLBACKS)
    # ===================================================================
    redis_url: str
    redis_password: Optional[str] = None
    celery_broker_url: str
    celery_result_backend: str
    
    # ===================================================================
    # Job Search Configuration
    # ===================================================================
    max_concurrent_jobs: int = 5
    job_search_timeout: int = 300
    job_application_delay: int = 2
    max_applications_per_day: int = 50
    job_search_sites: str = "linkedin,indeed,glassdoor"
    
    # ===================================================================
    # File Processing Configuration
    # ===================================================================
    upload_dir: str = "/app/uploads"
    max_file_size: int = 10485760  # 10MB
    supported_formats: str = "pdf,doc,docx,txt"
    
    # ===================================================================
    # API Security (REQUIRED)
    # ===================================================================
    api_key: str
    enable_api_auth: bool = True
    
    # ===================================================================
    # Performance Configuration
    # ===================================================================
    max_workers: int = 4
    request_timeout: int = 300
    retry_attempts: int = 3
    retry_delay: int = 1
    
    # ===================================================================
    # LLM Configuration
    # ===================================================================
    llm_cache_enabled: bool = True
    llm_cache_ttl: int = 3600
    llm_max_retries: int = 3
    llm_retry_delay: int = 2
    
    # ===================================================================
    # Monitoring & Analytics
    # ===================================================================
    enable_metrics: bool = True
    metrics_interval: int = 60
    sentry_dsn: Optional[str] = None
    enable_logging: bool = True
    log_format: str = "json"
    
    # ===================================================================
    # Rate Limiting
    # ===================================================================
    enable_rate_limiting: bool = True
    rate_limit_per_minute: int = 100
    rate_limit_per_hour: int = 1000
    
    # ===================================================================
    # Health Check Configuration
    # ===================================================================
    health_check_enabled: bool = True
    health_check_interval: int = 30
    
    # ===================================================================
    # Development Settings
    # ===================================================================
    enable_docs: bool = True
    enable_cors: bool = True
    dev_cors_origins: str = ""
    enable_request_logging: bool = True
    enable_job_scraping: bool = True
    
    @property
    def job_search_sites_list(self) -> List[str]:
        """Get job search sites as a list"""
        if not self.job_search_sites.strip():
            return ["linkedin", "indeed", "glassdoor"]
        return [site.strip() for site in self.job_search_sites.split(",")]
    
    @property
    def supported_formats_list(self) -> List[str]:
        """Get supported formats as a list"""
        if not self.supported_formats.strip():
            return ["pdf", "doc", "docx", "txt"]
        return [fmt.strip() for fmt in self.supported_formats.split(",")]
    
    @property
    def dev_cors_origins_list(self) -> List[str]:
        """Get dev CORS origins as a list"""
        if not self.dev_cors_origins.strip():
            return []
        return [origin.strip() for origin in self.dev_cors_origins.split(",")]
    
    @property
    def is_development(self) -> bool:
        return self.environment == "development"
    
    @property
    def is_production(self) -> bool:
        return self.environment == "production"
    
    @property
    def is_staging(self) -> bool:
        return self.environment == "staging"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()

# Global settings instance
settings = get_settings()

# Environment validation
def validate_environment():
    """Validate critical environment variables"""
    errors = []
    
    # Validate required fields
    if not settings.openai_api_key:
        errors.append("OPENAI_API_KEY is required")
    if not settings.backend_base_url:
        errors.append("BACKEND_BASE_URL is required")
    if not settings.backend_api_key:
        errors.append("BACKEND_API_KEY is required")
    if not settings.redis_url:
        errors.append("REDIS_URL is required")
    if not settings.celery_broker_url:
        errors.append("CELERY_BROKER_URL is required")
    if not settings.celery_result_backend:
        errors.append("CELERY_RESULT_BACKEND is required")
    if not settings.api_key:
        errors.append("AGENT_API_KEY is required")
    
    # Production-specific validations
    if settings.is_production:
        if settings.api_key and settings.api_key == "agent-secret-key-12345":
            errors.append("AGENT_API_KEY must be changed from default in production")
        
        if settings.openai_api_key and len(settings.openai_api_key) < 20:
            errors.append("OPENAI_API_KEY appears to be invalid in production")
    
    if errors:
        raise ValueError(f"Environment validation failed: {', '.join(errors)}")

# Validate environment on import (only in production)
# Temporarily disable validation for development
# if os.getenv("ENVIRONMENT", "development") == "production":
#     validate_environment() 