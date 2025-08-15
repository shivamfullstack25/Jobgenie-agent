# 🖼️ JobGenie Architecture Diagrams

This document contains visual representations of the JobGenie platform architecture using Mermaid diagrams.

## 🏗️ High-Level System Architecture

```mermaid
graph TB
    subgraph "🌐 Client Layer"
        A[👤 User]
        A --> B[🌍 Web Browser]
    end

    subgraph "🎨 Frontend Layer"
        B --> C[⚛️ React App<br/>Port 3000]
        C --> D[🌐 Nginx<br/>Reverse Proxy]
    end

    subgraph "🔧 Backend Layer"
        D -->|API Requests| E[🚀 FastAPI Backend<br/>Port 8000]
        E --> F[🔐 Authentication<br/>JWT + CORS]
        E --> G[📁 File Upload<br/>Resume Processing]
        E --> H[📊 API Endpoints<br/>REST + WebSocket]
    end

    subgraph "🤖 AI Agent Layer"
        E -->|AI Tasks| I[🧠 Agent Service<br/>Port 9000]
        I --> J[👥 CrewAI<br/>Multi-Agent System]
        I --> K[🦜 LangChain<br/>LLM Orchestration]
        I --> L[🎭 Playwright<br/>Browser Automation]
    end

    subgraph "🗄️ Data Layer"
        E --> M[🐘 PostgreSQL<br/>Port 5432]
        E --> N[🔴 Redis<br/>Port 6379]
        I --> N
    end

    subgraph "⚙️ Background Processing"
        N --> O[🌶️ Celery Workers]
        N --> P[⏰ Celery Beat<br/>Scheduler]
    end

    subgraph "🌍 External Services"
        I --> Q[🧠 OpenAI API]
        I --> R[💼 LinkedIn]
        I --> S[💼 Indeed]
        I --> T[💼 Glassdoor]
    end

    style A fill:#e1f5fe
    style C fill:#f3e5f5
    style E fill:#e8f5e8
    style I fill:#fff3e0
    style M fill:#fce4ec
    style N fill:#ffebee
```

## 🔄 Data Flow Architecture

```mermaid
flowchart LR
    subgraph "📱 User Interface"
        A[👤 User Action]
    end

    subgraph "🎨 Frontend"
        B[⚛️ React Component]
        C[🐻 Zustand Store]
        D[🌐 API Client]
    end

    subgraph "🔧 Backend API"
        E[🚀 FastAPI Router]
        F[📊 Business Logic]
        G[🗄️ Data Access Layer]
    end

    subgraph "🤖 AI Processing"
        H[🧠 Agent Controller]
        I[👥 CrewAI Agents]
        J[🦜 LangChain Tools]
    end

    subgraph "💾 Data Storage"
        K[🐘 PostgreSQL]
        L[🔴 Redis Cache]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    H --> I
    I --> J
    G --> K
    F --> L
    J --> L

    style A fill:#e3f2fd
    style B fill:#f1f8e9
    style E fill:#fff8e1
    style H fill:#fce4ec
    style K fill:#f3e5f5
    style L fill:#ffebee
```

## 🏭 Microservice Architecture

```mermaid
graph TB
    subgraph "🌐 Load Balancer"
        LB[⚖️ Nginx/Traefik]
    end

    subgraph "🎨 Frontend Service"
        FE[⚛️ React App<br/>+ Nginx<br/>Port 3000]
    end

    subgraph "🔧 Backend Service"
        BE[🚀 FastAPI<br/>Port 8000]
        BW[🌶️ Celery Workers]
        BS[⏰ Celery Beat]
    end

    subgraph "🤖 Agent Service"
        AG[🧠 AI Agent<br/>Port 9000]
        CR[👥 CrewAI]
        LC[🦜 LangChain]
        PW[🎭 Playwright]
    end

    subgraph "🗄️ Data Services"
        DB[🐘 PostgreSQL<br/>Port 5432]
        RD[🔴 Redis<br/>Port 6379]
    end

    subgraph "🌍 External APIs"
        OAI[🧠 OpenAI]
        LI[💼 LinkedIn]
        IN[💼 Indeed]
        GL[💼 Glassdoor]
    end

    LB --> FE
    LB --> BE
    FE -.->|API Calls| BE
    BE -.->|AI Tasks| AG
    BE --> DB
    BE --> RD
    AG --> RD
    BW --> RD
    BS --> RD
    AG --> CR
    AG --> LC
    AG --> PW
    CR --> OAI
    LC --> OAI
    PW --> LI
    PW --> IN
    PW --> GL

    style LB fill:#bbdefb
    style FE fill:#c8e6c9
    style BE fill:#fff9c4
    style AG fill:#ffccbc
    style DB fill:#d1c4e9
    style RD fill:#ffcdd2
```

## 📊 Database Schema Overview

```mermaid
erDiagram
    Users ||--o{ Resumes : owns
    Users ||--o{ JobApplications : applies
    Users ||--o{ SavedJobs : saves
    Users ||--o{ ChatHistory : has
    
    Resumes ||--o{ ResumeAnalysis : analyzed_by
    Jobs ||--o{ JobApplications : applied_to
    Jobs ||--o{ SavedJobs : saved_as
    
    Users {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        timestamp created_at
        timestamp updated_at
        boolean is_active
    }
    
    Resumes {
        uuid id PK
        uuid user_id FK
        string filename
        string file_path
        json parsed_content
        timestamp uploaded_at
    }
    
    Jobs {
        uuid id PK
        string title
        string company
        string location
        text description
        string salary_range
        string job_url
        string source_platform
        timestamp scraped_at
    }
    
    JobApplications {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        string status
        text cover_letter
        timestamp applied_at
        json application_data
    }
    
    ResumeAnalysis {
        uuid id PK
        uuid resume_id FK
        json skills_extracted
        json experience_analysis
        json improvement_suggestions
        timestamp analyzed_at
    }
    
    ChatHistory {
        uuid id PK
        uuid user_id FK
        text message
        text response
        string message_type
        timestamp created_at
    }
    
    SavedJobs {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        timestamp saved_at
    }
```

## 🔄 AI Agent Workflow

```mermaid
flowchart TD
    A[📥 Receive Task] --> B{🔍 Task Type?}
    
    B -->|Resume Analysis| C[📄 Resume Agent]
    B -->|Job Search| D[🔍 Job Search Agent]
    B -->|Cover Letter| E[✍️ Writer Agent]
    B -->|Auto Apply| F[🤖 Application Agent]
    B -->|Chat| G[💬 Chat Agent]
    
    C --> C1[📊 Parse Resume]
    C1 --> C2[🧠 Extract Skills]
    C2 --> C3[💡 Generate Insights]
    C3 --> H[✅ Return Results]
    
    D --> D1[🌐 Search LinkedIn]
    D1 --> D2[🌐 Search Indeed]
    D2 --> D3[🌐 Search Glassdoor]
    D3 --> D4[🔄 Aggregate Results]
    D4 --> H
    
    E --> E1[🏢 Research Company]
    E1 --> E2[📝 Generate Content]
    E2 --> E3[✨ Personalize]
    E3 --> H
    
    F --> F1[🌐 Open Browser]
    F1 --> F2[🔐 Login to Platform]
    F2 --> F3[📝 Fill Application]
    F3 --> F4[📤 Submit Application]
    F4 --> H
    
    G --> G1[🧠 Process Message]
    G1 --> G2[🔍 Generate Response]
    G2 --> H
    
    H --> I[💾 Store Results]
    I --> J[📨 Send Response]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#ffebee
    style G fill:#f1f8e9
    style H fill:#e0f2f1
```

## 🔐 Authentication & Security Flow

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant F as 🎨 Frontend
    participant B as 🔧 Backend
    participant DB as 🗄️ Database
    participant A as 🤖 Agent

    U->>F: 1. Login Request
    F->>B: 2. POST /auth/login
    B->>DB: 3. Validate Credentials
    DB-->>B: 4. User Data
    B->>B: 5. Generate JWT
    B-->>F: 6. JWT Token + Refresh Token
    F->>F: 7. Store Tokens
    F-->>U: 8. Login Success
    
    Note over F: User makes API request
    F->>B: 9. API Request + JWT
    B->>B: 10. Validate JWT
    B->>A: 11. Forward Request + API Key
    A->>A: 12. Validate API Key
    A-->>B: 13. AI Response
    B-->>F: 14. API Response
    F-->>U: 15. Display Results
    
    Note over F: Token refresh
    F->>B: 16. Refresh Token
    B->>B: 17. Validate Refresh Token
    B-->>F: 18. New JWT Token
```

## 🌐 Network Architecture

```mermaid
graph TB
    subgraph "🌍 Internet"
        I[🌐 Internet]
    end
    
    subgraph "🔒 Docker Network: jobgenie-network"
        subgraph "🎨 Frontend Tier"
            F[⚛️ React App<br/>frontend:80]
            N[🌐 Nginx<br/>Reverse Proxy]
        end
        
        subgraph "🔧 Application Tier"
            B[🚀 Backend API<br/>backend:8000]
            A[🤖 Agent Service<br/>agent:9000]
            W[🌶️ Workers<br/>celery-worker]
            S[⏰ Scheduler<br/>celery-beat]
        end
        
        subgraph "🗄️ Data Tier"
            DB[🐘 PostgreSQL<br/>postgres:5432]
            R[🔴 Redis<br/>redis:6379]
        end
    end
    
    subgraph "🌍 External Services"
        E1[🧠 OpenAI API]
        E2[💼 Job Platforms]
    end
    
    I -->|Port 3000| F
    I -->|Port 8000| B
    I -->|Port 9000| A
    
    F --> N
    N -.->|/api/*| B
    B -.->|HTTP| A
    B --> DB
    B --> R
    A --> R
    W --> R
    S --> R
    
    A -->|HTTPS| E1
    A -->|HTTPS| E2
    
    style I fill:#e3f2fd
    style F fill:#e8f5e8
    style B fill:#fff3e0
    style A fill:#fce4ec
    style DB fill:#f3e5f5
    style R fill:#ffebee
```

## 🚀 Deployment Architecture

```mermaid
graph TB
    subgraph "🏗️ Development"
        D1[💻 Local Dev]
        D2[🐳 Docker Compose]
        D3[🔧 Hot Reload]
    end
    
    subgraph "🧪 Testing"
        T1[🤖 Unit Tests]
        T2[🔗 Integration Tests]
        T3[🌐 E2E Tests]
    end
    
    subgraph "📦 CI/CD Pipeline"
        C1[📝 Code Commit]
        C2[🔨 Build Images]
        C3[🧪 Run Tests]
        C4[📤 Push to Registry]
    end
    
    subgraph "🚀 Production"
        P1[☸️ Kubernetes]
        P2[🐳 Docker Swarm]
        P3[🌐 Cloud Providers]
    end
    
    subgraph "📊 Monitoring"
        M1[📈 Prometheus]
        M2[📊 Grafana]
        M3[🚨 AlertManager]
    end
    
    D1 --> D2
    D2 --> D3
    D3 --> T1
    T1 --> T2
    T2 --> T3
    T3 --> C1
    C1 --> C2
    C2 --> C3
    C3 --> C4
    C4 --> P1
    C4 --> P2
    C4 --> P3
    P1 --> M1
    P2 --> M1
    P3 --> M1
    M1 --> M2
    M1 --> M3
    
    style D1 fill:#e8f5e8
    style T1 fill:#fff3e0
    style C1 fill:#f3e5f5
    style P1 fill:#e1f5fe
    style M1 fill:#fce4ec
```

## 🔄 Request Flow Sequence

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant F as 🎨 Frontend
    participant N as 🌐 Nginx
    participant B as 🔧 Backend
    participant A as 🤖 Agent
    participant DB as 🗄️ Database
    participant R as 🔴 Redis
    participant OAI as 🧠 OpenAI

    U->>F: 1. Upload Resume
    F->>N: 2. POST /api/resume/upload
    N->>B: 3. Proxy to Backend
    B->>DB: 4. Store File Metadata
    B->>A: 5. POST /analyze
    A->>OAI: 6. Parse Resume Content
    OAI-->>A: 7. Parsed Data
    A->>R: 8. Cache Results
    A-->>B: 9. Analysis Results
    B->>DB: 10. Store Analysis
    B-->>N: 11. Response
    N-->>F: 12. Proxy Response
    F-->>U: 13. Display Insights
    
    Note over U,OAI: Generate Cover Letter
    U->>F: 14. Request Cover Letter
    F->>B: 15. POST /cover-letter
    B->>A: 16. Generate with Job Details
    A->>OAI: 17. Generate Content
    OAI-->>A: 18. Cover Letter Text
    A-->>B: 19. Generated Letter
    B-->>F: 20. Return Letter
    F-->>U: 21. Display Letter
```

---

## 📊 Diagram Legend

| Symbol | Meaning |
|--------|---------|
| 👤 | User/Human Actor |
| 🎨 | Frontend Components |
| 🔧 | Backend Services |
| 🤖 | AI/Agent Services |
| 🗄️ | Database Systems |
| 🔴 | Cache/Queue Systems |
| 🌐 | Network/Proxy |
| 🐳 | Container/Docker |
| ☸️ | Orchestration |
| 📊 | Monitoring/Analytics |
| 🔒 | Security Components |
| 🌍 | External Services |

---

These diagrams provide a comprehensive visual overview of the JobGenie platform architecture, from high-level system design to detailed component interactions. They can be rendered in any Markdown viewer that supports Mermaid diagrams. 