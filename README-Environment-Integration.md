# JobGenie Environment Variable Integration Guide

Complete guide for environment-based configuration across the JobGenie platform.

## 🎯 Overview

JobGenie now supports complete environment-based configuration, allowing seamless switching between local, staging, and production deployments. All hardcoded values have been replaced with environment variables.

## 📂 Environment File Structure

```
JobGenie/
├── .env                        # Main environment variables
├── env.template               # Main environment template
├── frontend/
│   ├── .env                   # Frontend environment variables
│   └── env.example            # Frontend environment template
├── backend/
│   ├── .env                   # Backend environment variables
│   └── env.example            # Backend environment template
├── agent/
│   ├── .env                   # Agent environment variables
│   └── env.example            # Agent environment template
├── environment-manager.sh     # Environment management script
└── test-environment-integration.sh  # Environment test suite
```

## 🚀 Quick Start

### 1. Set Up Environment Files

```bash
# Copy templates to create environment files
cp env.template .env
cp frontend/env.example frontend/.env
cp backend/env.example backend/.env
cp agent/env.example agent/.env

# Or use the environment manager
./environment-manager.sh setup local
```

### 2. Configure Required Variables

Edit the `.env` files with your actual values:

**Main `.env`:**
```bash
OPENAI_API_KEY=sk-your-openai-api-key-here
POSTGRES_PASSWORD=your-secure-database-password
REDIS_PASSWORD=your-secure-redis-password
SECRET_KEY=your-super-secret-jwt-key-min-32-characters
```

### 3. Validate Configuration

```bash
# Validate all environment configurations
./environment-manager.sh validate

# Test environment integration
./test-environment-integration.sh
```

### 4. Start the Platform

```bash
# Start with environment-based configuration
./start-jobgenie.sh

# Or with Docker Compose
docker-compose up --build
```

## 🔧 Service Configuration

### Frontend (React + Vite)

**Key Environment Variables:**
- `VITE_API_BASE_URL` - Backend API URL
- `VITE_WS_URL` - WebSocket URL
- `VITE_ENABLE_DARK_MODE` - Feature flag for dark mode
- `VITE_FIREBASE_API_KEY` - Firebase configuration
- `VITE_DEBUG` - Debug mode toggle

**Configuration Loading:**
```typescript
// frontend/src/config/environment.ts
const config = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  enableDarkMode: import.meta.env.VITE_ENABLE_DARK_MODE === 'true',
  debug: import.meta.env.VITE_DEBUG === 'true',
};
```

**Usage in Components:**
```typescript
import { useEnvironment } from '../hooks/useEnvironment';

const MyComponent = () => {
  const { apiBaseUrl, features } = useEnvironment();
  
  return (
    <div>
      {features.darkMode && <DarkModeToggle />}
    </div>
  );
};
```

### Backend (FastAPI)

**Key Environment Variables:**
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection URL
- `OPENAI_API_KEY` - OpenAI API key
- `AGENT_BASE_URL` - Agent service URL
- `SECRET_KEY` - JWT secret key

**Configuration Loading:**
```python
# backend/app/core/config.py
from pydantic import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    openai_api_key: str
    agent_base_url: str = "http://agent:9000"
    
    class Config:
        env_file = ".env"
```

**Usage in Application:**
```python
from app.core.config import settings

# Database connection
engine = create_engine(settings.database_url)

# Agent client
agent_client = AgentClient(base_url=settings.agent_base_url)
```

### Agent (AI Service)

**Key Environment Variables:**
- `OPENAI_API_KEY` - OpenAI API key
- `PLAYWRIGHT_HEADLESS` - Browser headless mode
- `LANGCHAIN_VERBOSE` - LangChain verbose logging
- `JOB_SEARCH_SITES` - Supported job platforms

**Configuration Loading:**
```python
# agent/app/core/config.py
class Settings(BaseSettings):
    openai_api_key: str
    playwright_headless: bool = True
    langchain_verbose: bool = False
    job_search_sites: List[str] = ["linkedin", "indeed", "glassdoor"]
```

**Usage in Services:**
```python
from app.core.config import settings

# LLM initialization
llm = ChatOpenAI(
    openai_api_key=settings.openai_api_key,
    model_name=settings.openai_model,
    temperature=settings.openai_temperature,
)

# Browser configuration
browser = await playwright.chromium.launch(
    headless=settings.playwright_headless
)
```

## 🐳 Docker Integration

### Environment File Loading

```yaml
# docker-compose.yml
services:
  backend:
    build: ./backend
    env_file:
      - ./backend/.env
    environment:
      - DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
```

### Build-time Variables (Frontend)

```yaml
frontend:
  build:
    context: ./frontend
    dockerfile: Dockerfile.production
    args:
      VITE_API_BASE_URL: http://backend:8000/api/v1
      VITE_ENVIRONMENT: ${ENVIRONMENT:-production}
```

### Runtime Environment Variables

```yaml
agent:
  env_file:
    - ./agent/.env
  environment:
    - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
    - PLAYWRIGHT_HEADLESS=${PLAYWRIGHT_HEADLESS:-true}
```

## 🌍 Environment Management

### Environment Manager Script

```bash
# Setup environment for specific deployment
./environment-manager.sh setup local       # Local development
./environment-manager.sh setup staging     # Staging deployment
./environment-manager.sh setup production  # Production deployment

# Switch between environments
./environment-manager.sh switch production

# Validate configuration
./environment-manager.sh validate backend

# Backup current environment
./environment-manager.sh backup

# Restore from backup
./environment-manager.sh restore backup-20241201-120000

# Show environment status
./environment-manager.sh status
```

### Environment-Specific Templates

Create environment-specific templates:

```bash
# Development environment
frontend/.env.local
backend/.env.local
agent/.env.local

# Staging environment
frontend/.env.staging
backend/.env.staging
agent/.env.staging

# Production environment
frontend/.env.production
backend/.env.production
agent/.env.production
```

## 🔍 Testing Environment Integration

### Automated Testing

```bash
# Run comprehensive environment integration tests
./test-environment-integration.sh
```

**Test Coverage:**
- Environment file creation and parsing
- Python dotenv loading (backend & agent)
- Docker Compose environment integration
- Variable substitution
- Frontend build args
- Configuration validation
- Service health checks
- Environment switching

### Manual Testing

**Test API Base URL Change:**
```bash
# Change frontend API URL
echo "VITE_API_BASE_URL=http://new-backend:8000/api/v1" >> frontend/.env

# Rebuild frontend
docker-compose build frontend

# Verify requests go to new URL
```

**Test Database Credentials:**
```bash
# Change database credentials
echo "POSTGRES_PASSWORD=new-password" >> backend/.env

# Restart backend
docker-compose restart backend

# Verify connection to new database
```

**Test OpenAI API Key:**
```bash
# Change OpenAI API key
echo "OPENAI_API_KEY=sk-new-key" >> agent/.env

# Restart agent
docker-compose restart agent

# Test LLM functionality
curl -X POST http://localhost:9000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

## 📊 Configuration Reference

### Complete Variable List

**Main Environment (`.env`):**
```bash
# General
ENVIRONMENT=production
DEBUG=false
VERSION=1.0.0

# Database
POSTGRES_USER=jobgenie_user
POSTGRES_PASSWORD=securepassword123
POSTGRES_DB=jobgenie_db
POSTGRES_PORT=5432

# Redis
REDIS_PASSWORD=redispassword123
REDIS_PORT=6379

# Security
SECRET_KEY=your-super-secret-jwt-key
AGENT_API_KEY=agent-secret-key-12345

# Services
FRONTEND_PORT=3000
BACKEND_PORT=8000
AGENT_PORT=9000

# OpenAI
OPENAI_API_KEY=sk-your-openai-api-key
```

**Frontend Variables (`frontend/.env`):**
```bash
# API Configuration
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws

# Application
VITE_APP_NAME=JobGenie
VITE_ENVIRONMENT=development

# Features
VITE_ENABLE_DARK_MODE=true
VITE_ENABLE_ANALYTICS=false
VITE_ENABLE_AI_FEATURES=true

# Firebase (optional)
VITE_FIREBASE_API_KEY=your_firebase_api_key
VITE_FIREBASE_PROJECT_ID=your_project_id

# Development
VITE_DEBUG=true
VITE_LOG_LEVEL=info
```

**Backend Variables (`backend/.env`):**
```bash
# Application
ENVIRONMENT=development
DEBUG=true
HOST=0.0.0.0
PORT=8000

# Database
POSTGRES_USER=jobgenie_user
POSTGRES_PASSWORD=securepassword123
POSTGRES_DB=jobgenie_db
DATABASE_HOST=postgres
DATABASE_URL=postgresql://user:pass@host:5432/db

# Redis
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1

# Agent
AGENT_BASE_URL=http://agent:9000
AGENT_API_KEY=agent-secret-key-12345

# Security
SECRET_KEY=your-super-secret-jwt-key
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# OpenAI
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4

# Email (optional)
SMTP_HOST=smtp.gmail.com
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
```

**Agent Variables (`agent/.env`):**
```bash
# Application
ENVIRONMENT=development
HOST=0.0.0.0
PORT=9000

# OpenAI
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.7

# Playwright
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_TIMEOUT=30000

# LangChain
LANGCHAIN_VERBOSE=false
LANGCHAIN_TRACING=false

# Redis
REDIS_URL=redis://redis:6379/0

# Job Search
JOB_SEARCH_SITES=linkedin,indeed,glassdoor
MAX_JOBS_PER_SEARCH=50

# LinkedIn
LINKEDIN_EMAIL=your_linkedin_email@example.com
LINKEDIN_PASSWORD=your_linkedin_password

# Security
API_KEY=agent-secret-key-12345
```

## 🚨 Security Best Practices

### Production Security

1. **Change Default Values:**
   ```bash
   # Generate secure passwords
   openssl rand -base64 32  # For SECRET_KEY
   openssl rand -base64 16  # For database passwords
   ```

2. **Use Environment-Specific Files:**
   ```bash
   # Don't commit .env files
   echo "*.env" >> .gitignore
   echo "!*.env.example" >> .gitignore
   ```

3. **Validate Required Variables:**
   ```bash
   # Use validation in configuration
   if not settings.openai_api_key:
       raise ValueError("OPENAI_API_KEY is required")
   ```

### Environment Isolation

1. **Separate Configurations:**
   - Local: `localhost` URLs, debug enabled
   - Staging: Staging URLs, limited debug
   - Production: Production URLs, debug disabled

2. **Resource Limits:**
   ```yaml
   # Different resource limits per environment
   deploy:
     resources:
       limits:
         memory: ${MEMORY_LIMIT:-1G}
         cpus: ${CPU_LIMIT:-0.5}
   ```

## 🔧 Troubleshooting

### Common Issues

**1. Environment Variables Not Loading:**
```bash
# Check if .env files exist
ls -la */.env

# Validate file syntax
./environment-manager.sh validate

# Check Docker Compose config
docker-compose config
```

**2. Variable Substitution Failing:**
```bash
# Check for undefined variables
docker-compose config 2>&1 | grep "WARNING"

# Set default values
export POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-defaultpass}
```

**3. Service Communication Issues:**
```bash
# Check service URLs in environment
grep -r "localhost" */.env

# Should use service names in Docker
# ✅ http://backend:8000
# ❌ http://localhost:8000
```

**4. Build Args Not Working:**
```bash
# Check if build args are passed correctly
docker-compose config | grep -A 10 "args:"

# Rebuild with no cache
docker-compose build --no-cache frontend
```

### Debug Commands

```bash
# Show resolved environment variables
docker-compose exec backend env | grep -E "DATABASE|REDIS|OPENAI"

# Test configuration loading
docker-compose exec backend python -c "from app.core.config import settings; print(settings.database_url)"

# Check file permissions
ls -la frontend/.env backend/.env agent/.env
```

## 📈 Migration Guide

### From Hardcoded to Environment-Based

**1. Identify Hardcoded Values:**
```bash
# Search for hardcoded URLs
grep -r "localhost:8000" --include="*.py" --include="*.ts" --include="*.js"

# Search for hardcoded API keys
grep -r "sk-" --include="*.py"
```

**2. Replace with Environment Variables:**
```python
# Before
DATABASE_URL = "postgresql://user:pass@localhost:5432/db"

# After  
DATABASE_URL = os.getenv("DATABASE_URL")
```

**3. Update Docker Configuration:**
```yaml
# Before
environment:
  - DATABASE_URL=postgresql://user:pass@postgres:5432/db

# After
environment:
  - DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
```

### Gradual Migration Strategy

1. **Phase 1:** Core configuration (database, Redis, API keys)
2. **Phase 2:** Feature flags and UI configuration
3. **Phase 3:** External service integration
4. **Phase 4:** Advanced configuration and optimization

## 🎉 Benefits Achieved

### ✅ **Environment Flexibility**
- Easy switching between local/staging/production
- No code changes for different deployments
- Environment-specific feature flags

### ✅ **Security Enhancement** 
- No sensitive data in code
- Environment-specific secrets
- Centralized secret management

### ✅ **Development Efficiency**
- Consistent development environments
- Easy onboarding for new developers
- Automated environment setup

### ✅ **Deployment Reliability**
- Configuration validation
- Environment-specific testing
- Rollback capabilities

### ✅ **Scalability**
- Service-specific configurations
- Dynamic resource allocation
- Feature toggle capabilities

---

**🌟 JobGenie is now fully environment-configurable!**

Use this guide to deploy and manage JobGenie across different environments with confidence. For additional support, refer to the environment manager script and test suite provided. 