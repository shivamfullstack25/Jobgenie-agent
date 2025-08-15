"""
Backend Configuration Management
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
    """Application settings loaded from environment variables"""
    
    # ===================================================================
    # Application Settings
    # ===================================================================
    app_name: str = "JobGenie Backend"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"
    
    # ===================================================================
    # Database Configuration (REQUIRED)
    # ===================================================================
    postgres_user: str
    postgres_password: str
    postgres_db: str
    database_host: str = "postgres"
    database_port: int = 5432
    
    # Database connection settings
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 3600
    
    # ===================================================================
    # Redis Configuration (WITH FALLBACKS)
    # ===================================================================
    redis_url: str
    redis_password: Optional[str] = None
    celery_broker_url: str
    celery_result_backend: str
    
    # ===================================================================
    # Agent Service Configuration (REQUIRED)
    # ===================================================================
    agent_base_url: str
    agent_api_key: str
    agent_timeout: int = 300
    agent_retry_attempts: int = 3
    
    # ===================================================================
    # Authentication & Security (REQUIRED)
    # ===================================================================
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    refresh_token_expire_days: int = 30
    bcrypt_rounds: int = 12
    
    # ===================================================================
    # OpenAI Configuration (REQUIRED)
    # ===================================================================
    openai_api_key: str
    openai_model: str = "gpt-4"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 2048
    
    # ===================================================================
    # Firebase Configuration (OPTIONAL)
    # ===================================================================
    firebase_project_id: Optional[str] = None
    firebase_private_key: Optional[str] = None
    firebase_client_email: Optional[str] = None
    firebase_api_key: Optional[str] = None
    firebase_auth_domain: Optional[str] = None
    firebase_storage_bucket: Optional[str] = None
    firebase_messaging_sender_id: Optional[str] = None
    firebase_app_id: Optional[str] = None
    
    # ===================================================================
    # Email Configuration (OPTIONAL)
    # ===================================================================
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from_name: str = "JobGenie"
    email_from_address: str = "noreply@jobgenie.com"
    
    # ===================================================================
    # File Upload Configuration
    # ===================================================================
    upload_dir: str = "/app/uploads"
    max_file_size: int = 10485760  # 10MB
    allowed_extensions: str = "pdf,doc,docx,txt"
    
    # ===================================================================
    # CORS Configuration (ENVIRONMENT DRIVEN)
    # ===================================================================
    cors_origins: str = ""
    cors_allow_credentials: bool = True
    
    # ===================================================================
    # Rate Limiting
    # ===================================================================
    enable_rate_limiting: bool = True
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 1000
    
    # ===================================================================
    # Monitoring & Analytics
    # ===================================================================
    sentry_dsn: Optional[str] = None
    enable_metrics: bool = True
    metrics_interval: int = 60
    
    # ===================================================================
    # External APIs (OPTIONAL)
    # ===================================================================
    linkedin_client_id: Optional[str] = None
    linkedin_client_secret: Optional[str] = None
    indeed_api_key: Optional[str] = None
    glassdoor_partner_id: Optional[str] = None
    glassdoor_key: Optional[str] = None
    
    # ===================================================================
    # Development Settings
    # ===================================================================
    enable_docs: bool = True
    auto_migrate: bool = False
    seed_test_data: bool = False
    log_sql_queries: bool = False
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as a list"""
        if not self.cors_origins.strip():
            return []
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def allowed_extensions_list(self) -> List[str]:
        """Get allowed extensions as a list"""
        if not self.allowed_extensions.strip():
            return ["pdf", "doc", "docx", "txt"]
        return [ext.strip() for ext in self.allowed_extensions.split(",")]
    
    @property
    def database_url(self) -> str:
        """Construct database URL from components"""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.database_host}:{self.database_port}/{self.postgres_db}"
        )
    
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
    if not settings.postgres_user:
        errors.append("POSTGRES_USER is required")
    if not settings.postgres_password:
        errors.append("POSTGRES_PASSWORD is required") 
    if not settings.postgres_db:
        errors.append("POSTGRES_DB is required")
    if not settings.redis_url:
        errors.append("REDIS_URL is required")
    if not settings.celery_broker_url:
        errors.append("CELERY_BROKER_URL is required")
    if not settings.celery_result_backend:
        errors.append("CELERY_RESULT_BACKEND is required")
    if not settings.agent_base_url:
        errors.append("AGENT_BASE_URL is required")
    if not settings.agent_api_key:
        errors.append("AGENT_API_KEY is required")
    if not settings.secret_key:
        errors.append("SECRET_KEY is required")
    if not settings.openai_api_key:
        errors.append("OPENAI_API_KEY is required")
    
    # Production-specific validations
    if settings.is_production:
        if settings.secret_key and len(settings.secret_key) < 32:
            errors.append("SECRET_KEY must be at least 32 characters in production")
        
        if settings.agent_api_key and settings.agent_api_key == "agent-secret-key-12345":
            errors.append("AGENT_API_KEY must be changed from default in production")
    
    if errors:
        raise ValueError(f"Environment validation failed: {', '.join(errors)}")

# Validate environment on import (temporarily disabled for development)
# validate_environment()
