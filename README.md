# 🚀 JobGenie: AI-Powered Job Search & Application Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://reactjs.org/)
[![CrewAI](https://img.shields.io/badge/CrewAI-Powered-orange.svg)](https://github.com/joaomdmoura/crewAI)

JobGenie is a comprehensive AI-driven job search and application platform that automates your entire job hunting process. From resume optimization to automated applications, JobGenie acts as your personal AI career coach.

## ✨ Features

### 🎯 Core Capabilities
- **📄 Resume Analysis**: AI-powered resume parsing and optimization
- **💡 Smart Insights**: Personalized career recommendations and skill gap analysis
- **📝 Cover Letter Generation**: Tailored cover letters for each job application
- **🔍 Intelligent Job Search**: Multi-platform job discovery with AI matching
- **🤖 Auto-Apply**: Automated job applications using browser automation
- **💬 AI Career Coach**: Interactive chat assistant for career guidance

### 🛠️ Technical Features
- **🏗️ Microservice Architecture**: Scalable and maintainable service design
- **🐳 Docker-First**: Complete containerization with Docker Compose
- **⚡ Real-time Updates**: WebSocket support for live notifications
- **🔒 Enterprise Security**: JWT authentication, CORS, and API security
- **📊 Performance Monitoring**: Built-in health checks and metrics
- **🌐 Multi-platform**: Support for LinkedIn, Indeed, Glassdoor, and more

---

## 🏗️ Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        A[React App<br/>Port 3000] 
        A1[Nginx<br/>Reverse Proxy]
    end

    subgraph "Backend Layer"
        B[FastAPI Backend<br/>Port 8000]
        B1[Authentication<br/>JWT + CORS]
        B2[File Upload<br/>Resume Processing]
    end

    subgraph "AI Agent Layer" 
        C[Agent Service<br/>Port 9000]
        C1[CrewAI<br/>Multi-Agent System]
        C2[LangChain<br/>LLM Orchestration]
        C3[Playwright<br/>Browser Automation]
    end

    subgraph "Data Layer"
        D[PostgreSQL<br/>Port 5432]
        E[Redis<br/>Port 6379]
    end

    subgraph "Background Processing"
        F[Celery Workers]
        F1[Celery Beat<br/>Scheduler]
    end

    A --> A1
    A1 -->|API Requests| B
    B --> B1
    B --> B2
    B -->|AI Tasks| C
    C --> C1
    C --> C2
    C --> C3
    B --> D
    B --> E
    E --> F
    E --> F1
    C --> E
```

---

## 🛠️ Tech Stack

### Frontend
- **⚛️ React 18** - Modern UI library with hooks
- **⚡ Vite** - Fast build tool and dev server
- **🎨 Tailwind CSS** - Utility-first CSS framework
- **🐻 Zustand** - Lightweight state management
- **🌐 Nginx** - Production web server and reverse proxy

### Backend
- **🚀 FastAPI** - High-performance Python API framework
- **🐘 PostgreSQL** - Robust relational database
- **🔴 Redis** - In-memory cache and message broker
- **🌶️ Celery** - Distributed task queue
- **🔐 JWT** - Secure authentication

### AI & Automation
- **🤖 CrewAI** - Multi-agent AI system
- **🦜 LangChain** - LLM application framework
- **🧠 OpenAI GPT-4** - Advanced language model
- **🎭 Playwright** - Browser automation for job applications
- **📊 Pandas** - Data processing and analysis

### DevOps & Infrastructure
- **🐳 Docker** - Containerization platform
- **🐙 Docker Compose** - Multi-container orchestration
- **📋 Health Checks** - Service monitoring
- **📊 Prometheus** - Metrics collection (ready)
- **🔍 Logging** - Structured application logging

---

## 📂 Project Structure

```
JobGenie/
├── 🎨 frontend/                    # React frontend application
│   ├── src/
│   │   ├── components/            # Reusable UI components
│   │   ├── pages/                 # Application pages
│   │   ├── hooks/                 # Custom React hooks
│   │   ├── store/                 # Zustand state management
│   │   └── utils/                 # Utility functions
│   ├── Dockerfile.production      # Production Docker build
│   ├── nginx.production.conf      # Nginx configuration
│   └── env.example                # Environment template
│
├── 🔧 backend/                     # FastAPI backend service
│   ├── app/
│   │   ├── api/                   # API route handlers
│   │   ├── core/                  # Core configuration
│   │   ├── models/                # Database models
│   │   ├── services/              # Business logic
│   │   └── utils/                 # Helper functions
│   ├── Dockerfile                 # Backend Docker build
│   ├── requirements.txt           # Python dependencies
│   └── env.example                # Environment template
│
├── 🤖 agent/                       # AI Agent microservice
│   ├── app/
│   │   ├── agents/                # CrewAI agent definitions
│   │   ├── tools/                 # LangChain tools
│   │   ├── services/              # AI service implementations
│   │   └── api/                   # Agent API endpoints
│   ├── Dockerfile                 # Agent Docker build
│   ├── requirements.txt           # Python dependencies
│   └── env.example                # Environment template
│
├── 🐳 Docker Configuration
│   ├── docker-compose.yml         # Main orchestration
│   ├── start-jobgenie.sh          # Startup script
│   ├── stop-jobgenie.sh           # Cleanup script
│   ├── test-full-stack.sh         # Test suite
│   └── env.template               # Global environment
│
└── 📚 Documentation
    ├── README.md                  # This file
    ├── diagrams.md                # Architecture diagrams
    ├── README-Docker-Compose.md   # Docker deployment guide
    └── API.md                     # API documentation
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker** >= 20.10
- **Docker Compose** >= 2.0
- **OpenAI API Key** (required for AI features)
- **8GB RAM** (recommended)
- **10GB Storage** (for images and data)

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/jobgenie.git
cd jobgenie
```

### 2. Environment Setup

```bash
# Copy environment templates
cp frontend/env.example frontend/.env
cp backend/env.example backend/.env
cp agent/env.example agent/.env
cp env.template .env

# Edit environment files with your configuration
nano .env                    # Global settings
nano backend/.env            # Backend-specific settings
nano agent/.env              # Agent-specific settings
nano frontend/.env           # Frontend-specific settings
```

**🔑 Required Environment Variables:**

```bash
# In .env and agent/.env
OPENAI_API_KEY=sk-your-openai-api-key-here

# In .env
POSTGRES_PASSWORD=your-secure-database-password
REDIS_PASSWORD=your-secure-redis-password
SECRET_KEY=your-super-secret-jwt-key-min-32-characters
```

### 3. Start Services

```bash
# Quick start (recommended)
./start-jobgenie.sh

# Or manually with Docker Compose
docker-compose up --build -d
```

### 4. Verify Installation

```bash
# Run comprehensive test suite
./test-full-stack.sh

# Or check services manually
curl http://localhost:3000/health.html  # Frontend
curl http://localhost:8000/health       # Backend
curl http://localhost:9000/health       # Agent
```

---

## 🌐 Service Access

| Service | URL | Description |
|---------|-----|-------------|
| **🎨 Frontend** | http://localhost:3000 | React dashboard and user interface |
| **🔧 Backend API** | http://localhost:8000 | FastAPI backend with auto-docs |
| **🤖 Agent API** | http://localhost:9000 | AI agent service with endpoints |
| **📊 API Docs** | http://localhost:8000/docs | Interactive API documentation |
| **🗄️ Database** | localhost:5432 | PostgreSQL database |
| **🔴 Cache** | localhost:6379 | Redis cache and task queue |
| **⚙️ Admin Panel** | http://localhost:5050 | PgAdmin (with --profile admin) |

---

## 📬 API Endpoints

### Authentication
```http
POST   /api/v1/auth/register        # User registration
POST   /api/v1/auth/login           # User login
POST   /api/v1/auth/refresh         # Token refresh
GET    /api/v1/auth/profile         # User profile
```

### Resume Management
```http
POST   /api/v1/resume/upload        # Upload resume file
GET    /api/v1/resume/parse         # Parse resume content
POST   /api/v1/resume/optimize      # Get optimization suggestions
DELETE /api/v1/resume/{id}          # Delete resume
```

### AI Services
```http
POST   /api/v1/insights/generate    # Generate career insights
POST   /api/v1/cover-letter/create  # Generate cover letter
POST   /api/v1/chat/message         # Chat with AI assistant
GET    /api/v1/chat/history         # Get chat history
```

### Job Management
```http
POST   /api/v1/jobs/search          # Search for jobs
GET    /api/v1/jobs/saved           # Get saved jobs
POST   /api/v1/jobs/apply           # Auto-apply to job
GET    /api/v1/jobs/applications    # Get application status
```

### Agent Endpoints
```http
GET    /agent/health                # Agent health check
POST   /agent/api/resume/analyze    # Resume analysis
POST   /agent/api/jobs/search       # Job search via agents
POST   /agent/api/apply/automate    # Automated job application
```

---

## 🧪 Testing

### Automated Testing

```bash
# Full stack test suite
./test-full-stack.sh

# Individual service tests
docker-compose exec backend pytest
docker-compose exec agent python -m pytest
docker-compose exec frontend npm test
```

### Manual Testing Workflow

1. **🎨 Frontend**: Navigate to http://localhost:3000
2. **👤 Register**: Create a new user account
3. **📄 Upload Resume**: Upload your resume file
4. **💡 Generate Insights**: Get AI-powered career recommendations
5. **🔍 Search Jobs**: Find relevant job opportunities
6. **📝 Generate Cover Letter**: Create tailored cover letters
7. **🤖 Auto-Apply**: Test automated job applications (sandbox mode)

### API Testing

```bash
# Health checks
curl http://localhost:8000/health
curl http://localhost:9000/health

# Authentication
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123","full_name":"Test User"}'

# Resume upload
curl -X POST http://localhost:8000/api/v1/resume/upload \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@resume.pdf"
```

---

## 🔧 Development

### Local Development Setup

```bash
# Start only required services for development
docker-compose up -d postgres redis

# Run backend locally
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Run frontend locally  
cd frontend
npm install
npm run dev

# Run agent locally
cd agent
pip install -r requirements.txt
uvicorn app.main:app --reload --port 9000
```

### Development Tools

```bash
# Backend hot reload
docker-compose up backend --build

# Frontend hot reload
docker-compose up frontend --build

# View logs
docker-compose logs -f [service-name]

# Database shell
docker-compose exec postgres psql -U jobgenie_user -d jobgenie_db

# Redis CLI
docker-compose exec redis redis-cli
```

### Code Quality

```bash
# Python code formatting
black backend/ agent/
isort backend/ agent/

# Frontend linting
cd frontend && npm run lint

# Type checking
cd backend && mypy .
cd frontend && npm run type-check
```

---

## 🚀 Deployment

### Production Deployment

```bash
# Set production environment
export ENVIRONMENT=production
export DEBUG=false

# Configure secure passwords
export POSTGRES_PASSWORD=$(openssl rand -base64 32)
export REDIS_PASSWORD=$(openssl rand -base64 32)
export SECRET_KEY=$(openssl rand -base64 32)

# Deploy
./start-jobgenie.sh
```

### Docker Compose Profiles

```bash
# Start with admin tools
docker-compose --profile admin up -d

# Start minimal stack
docker-compose up -d postgres redis backend

# Scale workers
docker-compose up -d --scale celery-worker=3
```

### Health Monitoring

```bash
# Service status
docker-compose ps

# Resource usage
docker stats

# Service logs
docker-compose logs -f --tail=100 [service-name]
```

---

## 🔒 Security

### Security Features
- **🔐 JWT Authentication** with refresh tokens
- **🛡️ API Rate Limiting** to prevent abuse
- **🔒 CORS Configuration** for secure cross-origin requests
- **🔑 Environment Variables** for sensitive data
- **🐳 Container Security** with non-root users
- **📡 Network Isolation** using Docker networks

### Security Best Practices
1. **Change default passwords** in production
2. **Use strong JWT secrets** (32+ characters)
3. **Enable HTTPS** with reverse proxy
4. **Regular security updates** for dependencies
5. **Monitor access logs** for suspicious activity

---

## 📊 Monitoring & Observability

### Built-in Monitoring
```bash
# Service health checks
curl http://localhost:3000/health.html
curl http://localhost:8000/health  
curl http://localhost:9000/health

# Container metrics
docker stats

# Service logs
docker-compose logs -f
```

### Production Monitoring (Coming Soon)
- **📊 Prometheus** - Metrics collection
- **📈 Grafana** - Dashboards and visualization
- **🚨 AlertManager** - Alerting and notifications
- **📋 Jaeger** - Distributed tracing

---

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Workflow

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Code Standards
- **Python**: Follow PEP 8, use Black for formatting
- **JavaScript/React**: Follow ESLint rules, use Prettier
- **Docker**: Multi-stage builds, security best practices
- **Documentation**: Update README and API docs

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **🤖 CrewAI** - Multi-agent AI framework
- **🦜 LangChain** - LLM application development
- **⚡ FastAPI** - Modern Python web framework  
- **⚛️ React** - Frontend UI library
- **🐳 Docker** - Containerization platform
- **🧠 OpenAI** - GPT models for AI capabilities

---

## 📞 Support

- **📧 Email**: support@jobgenie.com
- **💬 Discord**: [JobGenie Community](https://discord.gg/jobgenie)
- **🐛 Issues**: [GitHub Issues](https://github.com/yourusername/jobgenie/issues)
- **📖 Documentation**: [Wiki](https://github.com/yourusername/jobgenie/wiki)

---

<div align="center">

**🎯 Happy Job Hunting with JobGenie! 🚀**

[![Star this repo](https://img.shields.io/github/stars/yourusername/jobgenie?style=social)](https://github.com/yourusername/jobgenie)
[![Follow @JobGenie](https://img.shields.io/twitter/follow/jobgenie?style=social)](https://twitter.com/jobgenie)

</div> 