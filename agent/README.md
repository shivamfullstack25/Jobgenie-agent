# JobGenie Agent Microservice

Specialized AI microservice for JobGenie platform providing resume analysis, job search automation, and conversational AI capabilities.

## Features

- **Resume Parsing & Analysis** - AI-powered resume parsing and detailed insights
- **Cover Letter Generation** - Personalized cover letters using CrewAI
- **Job Search & Matching** - Intelligent job search with recommendations
- **Auto-Apply Workflow** - Automated job application using Playwright
- **Chat Agent** - LangChain-powered conversational AI
- **Company Research** - Automated company information gathering

## Technology Stack

- **Framework**: FastAPI
- **AI/ML**: CrewAI, LangChain, OpenAI GPT
- **Automation**: Playwright
- **Document Processing**: pdfminer, python-docx
- **Language**: Python 3.11

## API Endpoints

### Resume Operations
- `POST /api/v1/parse_resume` - Parse resume from file upload
- `POST /api/v1/parse_resume_text` - Parse resume from text
- `POST /api/v1/analyze_resume` - Analyze resume and provide insights

### AI Services
- `POST /api/v1/generate_insights` - Generate career insights
- `POST /api/v1/generate_cover_letter` - Create personalized cover letter
- `POST /api/v1/search_jobs` - Search jobs with AI recommendations
- `POST /api/v1/auto_apply` - Automated job applications

### Chat
- `POST /api/v1/chat` - Conversational AI
- `GET /api/v1/chat/history/{conversation_id}` - Get chat history
- `DELETE /api/v1/chat/history/{conversation_id}` - Clear chat history

### Health
- `GET /health` - Service health check

## Quick Start

### Development

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Set Environment Variables**
   ```bash
   export OPENAI_API_KEY="your-openai-key"
   export ENVIRONMENT="development"
   ```

3. **Run the Service**
   ```bash
   python -m app.main
   ```

4. **Access API Documentation**
   - Swagger UI: http://localhost:9000/docs
   - ReDoc: http://localhost:9000/redoc

### Docker

1. **Build Image**
   ```bash
   docker build -t jobgenie-agent .
   ```

2. **Run Container**
   ```bash
   docker run -p 9000:9000 \
     -e OPENAI_API_KEY="your-key" \
     jobgenie-agent
   ```

## Configuration

Environment variables:

- `OPENAI_API_KEY` - OpenAI API key (required)
- `OPENAI_MODEL` - OpenAI model (default: gpt-4)
- `ENVIRONMENT` - Environment (development/production)
- `AGENT_HOST` - Host address (default: 0.0.0.0)
- `AGENT_PORT` - Port number (default: 9000)
- `BACKEND_URL` - Backend service URL
- `REDIS_URL` - Redis connection URL
- `STORAGE_PATH` - File storage path
- `LOG_LEVEL` - Logging level (default: INFO)

## Testing

Test the chat endpoint:

```bash
curl -X POST "http://localhost:9000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "What are my strengths?"}'
```

## Development

### Project Structure
```
agent/
├── app/
│   ├── main.py              # FastAPI application
│   ├── api/                 # API endpoints
│   │   ├── resume.py
│   │   ├── insights.py
│   │   ├── cover_letter.py
│   │   ├── jobs.py
│   │   ├── auto_apply.py
│   │   └── chat.py
│   ├── services/            # Core services
│   │   ├── crewai_service.py
│   │   ├── langchain_service.py
│   │   └── playwright_service.py
│   └── core/                # Configuration
│       ├── config.py
│       └── logging.py
├── requirements.txt
├── Dockerfile
└── README.md
```

### Adding New Features

1. **New API Endpoint**: Add to appropriate file in `app/api/`
2. **New Service**: Create in `app/services/`
3. **Configuration**: Update `app/core/config.py`

## Production Deployment

1. **Environment Setup**
   - Set production environment variables
   - Configure Redis for caching
   - Set up monitoring and logging

2. **Docker Deployment**
   ```bash
   docker run -d \
     --name jobgenie-agent \
     -p 9000:9000 \
     -e OPENAI_API_KEY="$OPENAI_API_KEY" \
     -e ENVIRONMENT="production" \
     jobgenie-agent
   ```

3. **Health Monitoring**
   - Monitor `/health` endpoint
   - Set up log aggregation
   - Configure alerts

## License

Copyright © 2024 JobGenie. All rights reserved. 