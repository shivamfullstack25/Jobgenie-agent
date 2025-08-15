# 📬 JobGenie API Documentation

Complete API reference for the JobGenie platform.

## 🔗 Base URLs

| Service | Development | Production |
|---------|-------------|------------|
| **Backend** | `http://localhost:8000` | `https://api.jobgenie.com` |
| **Agent** | `http://localhost:9000` | `https://agent.jobgenie.com` |
| **Frontend** | `http://localhost:3000` | `https://app.jobgenie.com` |

## 🔐 Authentication

JobGenie uses JWT (JSON Web Tokens) for authentication.

### Headers
```http
Authorization: Bearer <your_jwt_token>
Content-Type: application/json
```

### Token Endpoints
```http
POST   /api/v1/auth/register     # User registration
POST   /api/v1/auth/login        # User login
POST   /api/v1/auth/refresh      # Refresh token
DELETE /api/v1/auth/logout       # Logout
```

---

## 👤 Authentication Endpoints

### Register User
```http
POST /api/v1/auth/register
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "full_name": "John Doe"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "full_name": "John Doe",
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

### Login User
```http
POST /api/v1/auth/login
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response:** Same as registration

---

## 📄 Resume Management

### Upload Resume
```http
POST /api/v1/resume/upload
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Request:**
```http
file: <resume.pdf>
```

**Response:**
```json
{
  "id": "resume-uuid",
  "filename": "resume.pdf",
  "file_size": 1024000,
  "uploaded_at": "2024-01-01T00:00:00Z",
  "status": "uploaded"
}
```

### Parse Resume
```http
GET /api/v1/resume/{resume_id}/parse
Authorization: Bearer <token>
```

**Response:**
```json
{
  "parsed_content": {
    "personal_info": {
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+1234567890"
    },
    "skills": ["Python", "JavaScript", "Docker"],
    "experience": [
      {
        "company": "Tech Corp",
        "position": "Software Engineer",
        "duration": "2020-2023",
        "description": "Developed web applications..."
      }
    ],
    "education": [
      {
        "institution": "University",
        "degree": "Computer Science",
        "year": "2020"
      }
    ]
  }
}
```

### Get Resume Analysis
```http
GET /api/v1/resume/{resume_id}/analysis
Authorization: Bearer <token>
```

**Response:**
```json
{
  "analysis": {
    "overall_score": 85,
    "strengths": [
      "Strong technical skills",
      "Relevant experience"
    ],
    "improvements": [
      "Add more quantified achievements",
      "Include industry keywords"
    ],
    "missing_skills": ["Kubernetes", "AWS"],
    "ats_score": 78
  }
}
```

---

## 💡 AI Insights

### Generate Career Insights
```http
POST /api/v1/insights/generate
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "resume_id": "resume-uuid",
  "target_role": "Senior Software Engineer",
  "industry": "Technology"
}
```

**Response:**
```json
{
  "insights": {
    "career_progression": "Strong technical foundation for senior roles",
    "skill_gaps": ["System Design", "Team Leadership"],
    "recommended_certifications": ["AWS Solutions Architect", "Kubernetes CKA"],
    "salary_range": "$120,000 - $150,000",
    "market_demand": "High",
    "improvement_suggestions": [
      "Highlight leadership experience",
      "Add system design projects"
    ]
  }
}
```

---

## 🔍 Job Search

### Search Jobs
```http
POST /api/v1/jobs/search
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "keywords": "Software Engineer",
  "location": "San Francisco, CA",
  "experience_level": "Mid",
  "job_type": "Full-time",
  "salary_min": 100000,
  "remote_ok": true,
  "limit": 50
}
```

**Response:**
```json
{
  "jobs": [
    {
      "id": "job-uuid",
      "title": "Senior Software Engineer",
      "company": "Tech Startup",
      "location": "San Francisco, CA",
      "salary_range": "$130k - $160k",
      "description": "We are looking for...",
      "requirements": ["5+ years experience", "Python", "Docker"],
      "posted_date": "2024-01-01",
      "job_url": "https://company.com/jobs/123",
      "source": "linkedin",
      "match_score": 92
    }
  ],
  "total_count": 150,
  "page": 1,
  "per_page": 50
}
```

### Save Job
```http
POST /api/v1/jobs/{job_id}/save
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Job saved successfully",
  "saved_at": "2024-01-01T00:00:00Z"
}
```

### Get Saved Jobs
```http
GET /api/v1/jobs/saved
Authorization: Bearer <token>
```

**Response:**
```json
{
  "saved_jobs": [
    {
      "job": {
        "id": "job-uuid",
        "title": "Senior Software Engineer",
        "company": "Tech Startup"
      },
      "saved_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

---

## 📝 Cover Letter Generation

### Generate Cover Letter
```http
POST /api/v1/cover-letter/generate
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "resume_id": "resume-uuid",
  "job_id": "job-uuid",
  "company_name": "Tech Startup",
  "position_title": "Senior Software Engineer",
  "tone": "professional",
  "length": "medium"
}
```

**Response:**
```json
{
  "cover_letter": {
    "content": "Dear Hiring Manager,\n\nI am writing to express my strong interest...",
    "word_count": 250,
    "generated_at": "2024-01-01T00:00:00Z"
  }
}
```

---

## 🤖 Auto-Apply

### Apply to Job
```http
POST /api/v1/jobs/{job_id}/apply
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "resume_id": "resume-uuid",
  "cover_letter_id": "cover-letter-uuid",
  "auto_apply": true,
  "platform": "linkedin"
}
```

**Response:**
```json
{
  "application_id": "application-uuid",
  "status": "submitted",
  "applied_at": "2024-01-01T00:00:00Z",
  "platform": "linkedin",
  "confirmation_number": "APP123456"
}
```

### Get Application Status
```http
GET /api/v1/applications/{application_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "application": {
    "id": "application-uuid",
    "job": {
      "title": "Senior Software Engineer",
      "company": "Tech Startup"
    },
    "status": "submitted",
    "applied_at": "2024-01-01T00:00:00Z",
    "platform": "linkedin",
    "timeline": [
      {
        "status": "submitted",
        "timestamp": "2024-01-01T00:00:00Z"
      }
    ]
  }
}
```

---

## 💬 AI Chat Assistant

### Send Chat Message
```http
POST /api/v1/chat/message
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "message": "How can I improve my resume for software engineering roles?",
  "context": {
    "resume_id": "resume-uuid",
    "current_role": "Junior Developer"
  }
}
```

**Response:**
```json
{
  "response": "Based on your resume, here are specific ways to improve it for software engineering roles: 1. Add more technical projects... 2. Quantify your achievements...",
  "suggestions": [
    "Add a projects section",
    "Include GitHub links",
    "Highlight problem-solving skills"
  ],
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Get Chat History
```http
GET /api/v1/chat/history
Authorization: Bearer <token>
```

**Response:**
```json
{
  "chat_history": [
    {
      "id": "chat-uuid",
      "message": "How can I improve my resume?",
      "response": "Based on your resume...",
      "timestamp": "2024-01-01T00:00:00Z"
    }
  ]
}
```

---

## 🤖 Agent Service Endpoints

### Agent Health Check
```http
GET /agent/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "uptime": 3600,
  "services": {
    "crewai": "operational",
    "langchain": "operational", 
    "playwright": "operational",
    "openai": "operational"
  }
}
```

### Resume Analysis (Agent)
```http
POST /agent/api/resume/analyze
X-API-Key: <agent_api_key>
```

**Request Body:**
```json
{
  "resume_content": "John Doe\nSoftware Engineer...",
  "analysis_type": "comprehensive"
}
```

**Response:**
```json
{
  "analysis": {
    "skills": ["Python", "JavaScript"],
    "experience_years": 5,
    "seniority_level": "Mid-level",
    "recommendations": [
      "Add more leadership experience",
      "Include system design skills"
    ]
  }
}
```

### Job Search (Agent)
```http
POST /agent/api/jobs/search
X-API-Key: <agent_api_key>
```

**Request Body:**
```json
{
  "query": "Senior Python Developer",
  "location": "Remote",
  "platforms": ["linkedin", "indeed"],
  "max_results": 50
}
```

**Response:**
```json
{
  "jobs": [
    {
      "title": "Senior Python Developer",
      "company": "RemoteTech",
      "location": "Remote",
      "description": "We are seeking...",
      "requirements": ["5+ years Python", "Django", "PostgreSQL"],
      "salary": "$120k - $140k",
      "url": "https://remotetch.com/jobs/123",
      "platform": "linkedin"
    }
  ]
}
```

---

## 📊 Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `201` | Created |
| `400` | Bad Request |
| `401` | Unauthorized |
| `403` | Forbidden |
| `404` | Not Found |
| `422` | Validation Error |
| `429` | Rate Limited |
| `500` | Internal Server Error |

## ⚠️ Error Responses

### Standard Error Format
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The provided data is invalid",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    }
  }
}
```

### Common Error Codes
- `AUTHENTICATION_REQUIRED` - No valid token provided
- `INVALID_CREDENTIALS` - Login failed
- `RESOURCE_NOT_FOUND` - Requested resource doesn't exist
- `VALIDATION_ERROR` - Request data validation failed
- `RATE_LIMIT_EXCEEDED` - Too many requests
- `AGENT_UNAVAILABLE` - AI agent service is down
- `FILE_TOO_LARGE` - Uploaded file exceeds size limit

---

## 🔄 Rate Limiting

| Endpoint | Rate Limit |
|----------|------------|
| Authentication | 10 requests/minute |
| File Upload | 5 requests/minute |
| AI Services | 20 requests/hour |
| Job Search | 100 requests/hour |
| General API | 1000 requests/hour |

## 📝 Request Examples

### cURL Examples

**Register User:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "securepass123",
    "full_name": "Test User"
  }'
```

**Upload Resume:**
```bash
curl -X POST http://localhost:8000/api/v1/resume/upload \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@resume.pdf"
```

**Search Jobs:**
```bash
curl -X POST http://localhost:8000/api/v1/jobs/search \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "keywords": "Python Developer",
    "location": "San Francisco",
    "remote_ok": true
  }'
```

### JavaScript Examples

**Using Fetch API:**
```javascript
// Login
const loginResponse = await fetch('http://localhost:8000/api/v1/auth/login', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123'
  })
});

const { access_token } = await loginResponse.json();

// Search Jobs
const jobsResponse = await fetch('http://localhost:8000/api/v1/jobs/search', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    keywords: 'Software Engineer',
    location: 'Remote'
  })
});

const jobs = await jobsResponse.json();
```

---

## 📖 Interactive Documentation

For interactive API documentation with request/response examples:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

---

This API documentation provides comprehensive coverage of all JobGenie endpoints with examples and detailed explanations for easy integration. 