# 🚀 JobGenie Frontend

A modern, responsive React application for JobGenie - an AI-powered job search automation platform. Built with TypeScript, Tailwind CSS, and modern React patterns for an exceptional user experience.

[![React 18](https://img.shields.io/badge/react-18+-61dafb.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/typescript-5.0+-3178c6.svg)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/tailwindcss-3.3+-06b6d4.svg)](https://tailwindcss.com/)
[![Vite](https://img.shields.io/badge/vite-5.0+-646cff.svg)](https://vitejs.dev/)

## 🌟 Features Overview

### 🤖 AI-Powered Core Features
- **Resume Analysis Dashboard** - AI-driven insights with strengths, weaknesses, and recommendations
- **Intelligent Job Matching** - Real-time job discovery with compatibility scoring and filtering
- **Cover Letter Generator** - Personalized cover letters with live preview and templates
- **Auto-Apply Automation** - Automated job applications with progress tracking and results

### 📊 Advanced User Features
- **Multi-Resume Management** - Upload, organize, and manage multiple resumes with tagging
- **Scheduler Controls** - Start, pause, resume automated job searches with real-time monitoring
- **Activity Timeline** - Comprehensive activity logs with advanced filtering and analytics
- **Data Export** - Professional PDF and CSV exports with background processing
- **User Profiles** - Complete profile management with avatar upload and preferences

### 🎨 Modern UI/UX
- **Responsive Design** - Mobile-first design that works perfectly on all devices
- **Dark Mode Support** - System, light, and dark theme options with smooth transitions
- **Component Library** - Beautiful, accessible components built with shadcn/ui
- **Real-Time Updates** - Live notifications and progress tracking with WebSocket
- **Loading States** - Skeleton loaders, spinners, and smooth loading transitions

## 🏗️ Architecture

```
frontend/
├── 🌐 src/
│   ├── 📱 pages/              # Application pages and routes
│   │   ├── Login.tsx          # Authentication interface
│   │   ├── Profile.tsx        # User profile management
│   │   ├── ResumeUpload.tsx   # Resume upload interface
│   │   ├── ResumeDetails.tsx  # Resume analysis and details
│   │   ├── ResumeInsights.tsx # AI-powered resume insights
│   │   ├── MultiResumeManager.tsx # Multi-resume management
│   │   ├── CoverLetter.tsx    # Cover letter generator
│   │   ├── JobMatches.tsx     # Job matching and discovery
│   │   ├── AutoApply.tsx      # Auto-apply automation
│   │   ├── SchedulerControls.tsx # Scheduler management
│   │   ├── SchedulerSettings.tsx # Advanced scheduler configuration
│   │   ├── ActivityLogs.tsx   # Activity timeline and analytics
│   │   ├── ExportLogs.tsx     # Data export interface
│   │   └── AdminDashboard.tsx # Admin system management
│   ├── 🧩 components/         # Reusable UI components
│   │   ├── ui/                # shadcn/ui component library
│   │   │   ├── button.tsx     # Button variants and styles
│   │   │   ├── card.tsx       # Card components with headers
│   │   │   ├── input.tsx      # Form input components
│   │   │   ├── badge.tsx      # Status and label badges
│   │   │   ├── progress.tsx   # Progress bars and indicators
│   │   │   ├── tabs.tsx       # Tabbed interface components
│   │   │   ├── dialog.tsx     # Modal dialog components
│   │   │   ├── select.tsx     # Dropdown selection components
│   │   │   ├── switch.tsx     # Toggle switch components
│   │   │   ├── textarea.tsx   # Multi-line text input
│   │   │   └── toaster.tsx    # Toast notification system
│   │   ├── Navigation.tsx     # Main navigation with user menu
│   │   ├── PrivateRoute.tsx   # Protected route wrapper
│   │   ├── AdminRoute.tsx     # Admin-only route wrapper
│   │   ├── LoadingSpinner.tsx # Loading state components
│   │   ├── PageWrapper.tsx    # Page layout wrapper
│   │   ├── ResumeCard.tsx     # Resume display card
│   │   ├── ResumeUpload.tsx   # Drag-and-drop file upload
│   │   └── DarkModeToggle.tsx # Theme switcher component
│   ├── 📡 api/                # API client and HTTP utilities
│   │   ├── axiosInstance.ts   # Configured Axios client
│   │   ├── authApi.ts         # Authentication API calls
│   │   ├── profileApi.ts      # User profile management
│   │   ├── resumeApi.ts       # Resume management and AI features
│   │   ├── autoApplyApi.ts    # Auto-apply automation
│   │   ├── schedulerControlApi.ts # Scheduler management
│   │   ├── activityLogsApi.ts # Activity tracking
│   │   ├── exportApi.ts       # Data export functionality
│   │   └── adminApi.ts        # Admin dashboard APIs
│   ├── 🏪 store/             # State management
│   │   ├── authStore.ts       # Authentication state (Zustand)
│   │   ├── themeStore.ts      # Theme preferences
│   │   └── notificationStore.ts # Notification state
│   ├── 🛠️ utils/             # Utility functions
│   │   ├── auth.ts            # Authentication helpers
│   │   ├── validation.ts      # Form validation utilities
│   │   ├── formatting.ts      # Data formatting helpers
│   │   └── constants.ts       # Application constants
│   ├── 🎨 styles/            # Global styles and themes
│   │   ├── globals.css        # Global CSS and Tailwind imports
│   │   └── components.css     # Component-specific styles
│   ├── 🔧 lib/               # External library configurations
│   │   └── utils.ts           # Tailwind CSS utilities (cn function)
│   ├── 🖼️ assets/           # Static assets
│   │   ├── images/            # Image assets
│   │   └── icons/             # Icon files
│   ├── 📋 types/             # TypeScript type definitions
│   │   ├── auth.ts            # Authentication types
│   │   ├── resume.ts          # Resume and analysis types
│   │   ├── jobs.ts            # Job matching types
│   │   └── api.ts             # API response types
│   ├── 🎯 App.tsx            # Main application component
│   ├── 🚪 main.tsx           # Application entry point
│   └── 📄 index.html         # HTML template
├── 🔧 public/                # Public static files
├── 📦 package.json           # Project dependencies and scripts
├── ⚙️ vite.config.ts         # Vite build configuration
├── 🎨 tailwind.config.js     # Tailwind CSS configuration
├── 📝 tsconfig.json          # TypeScript configuration
├── 🔍 .eslintrc.json         # ESLint configuration
└── 📖 README.md              # This documentation
```

## 🚀 Quick Start

### Prerequisites
- **Node.js 18+** with npm or yarn
- **Modern Browser** with ES2020+ support

### Installation

1. **Clone and Setup**
```bash
git clone <repository-url>
cd frontend

# Install dependencies
npm install
# or
yarn install
```

2. **Environment Configuration**
```bash
# Create environment file
cp .env.example .env.local

# Edit with your configuration
nano .env.local
```

Required environment variables:
```bash
# Backend API Configuration
VITE_API_BASE_URL=http://localhost:8000
VITE_API_VERSION=v1

# Authentication
VITE_JWT_SECRET=your-jwt-secret

# Feature Flags
VITE_ENABLE_DARK_MODE=true
VITE_ENABLE_NOTIFICATIONS=true
VITE_ENABLE_ANALYTICS=true

# External Services (Optional)
VITE_PUSHER_APP_KEY=your-pusher-key
VITE_GOOGLE_ANALYTICS_ID=your-ga-id
```

3. **Start Development Server**
```bash
# Start development server
npm run dev
# or
yarn dev

# Application will be available at http://localhost:5173
```

4. **Build for Production**
```bash
# Build optimized production bundle
npm run build
# or
yarn build

# Preview production build
npm run preview
```

## 📚 Comprehensive Feature Documentation

### 🔐 Authentication & User Management

#### Login/Registration System
- **JWT-based Authentication** with secure token storage
- **Protected Routes** with automatic redirection
- **Session Management** with token refresh
- **Role-based Access Control** for admin features

```typescript
// Authentication Flow
const { login, logout, user, isAuthenticated } = useAuthStore();

// Login with credentials
await login({ email, password });

// Automatic token refresh
useEffect(() => {
  const refreshToken = async () => {
    if (isTokenExpiring()) {
      await refreshAccessToken();
    }
  };
  
  const interval = setInterval(refreshToken, 5 * 60 * 1000); // 5 minutes
  return () => clearInterval(interval);
}, []);
```

#### User Profile Management
- **Complete Profile Editor** with real-time validation
- **Avatar Upload** with drag-and-drop and image optimization
- **Job Preferences** with skills, locations, and job types
- **Privacy Settings** and notification preferences

### 📄 Resume Management System

#### Multi-Resume Support
```typescript
// Resume Management Features
const {
  resumes,
  uploadResume,
  setDefaultResume,
  deleteResume,
  updateResumeMetadata
} = useResumeStore();

// Upload with progress tracking
const handleUpload = async (file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await uploadResume(formData, {
    onUploadProgress: (progress) => {
      setUploadProgress(Math.round((progress.loaded * 100) / progress.total));
    }
  });
  
  if (response.success) {
    toast.success('Resume uploaded successfully!');
    await fetchResumes(); // Refresh list
  }
};
```

#### Resume Analysis Dashboard
- **AI-Powered Insights** with strengths, weaknesses, and suggestions
- **Skills Analysis** with gap identification and recommendations
- **Experience Assessment** with level classification
- **Improvement Suggestions** with actionable recommendations

```typescript
// Resume Insights Component
const ResumeInsights: React.FC = ({ resumeId }) => {
  const [insights, setInsights] = useState<ResumeInsights | null>(null);
  const [loading, setLoading] = useState(false);

  const generateInsights = async () => {
    setLoading(true);
    try {
      const response = await generateResumeInsights(resumeId);
      setInsights(response.data);
      
      // Show success notification
      toast.success('Resume analysis completed!');
    } catch (error) {
      toast.error('Failed to analyze resume');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>AI-Powered Resume Analysis</CardTitle>
        <CardDescription>
          Get intelligent insights to improve your resume
        </CardDescription>
      </CardHeader>
      <CardContent>
        {loading ? (
          <ResumeAnalysisLoading />
        ) : insights ? (
          <ResumeInsightsDisplay insights={insights} />
        ) : (
          <Button onClick={generateInsights}>
            Generate Insights
          </Button>
        )}
      </CardContent>
    </Card>
  );
};
```

### 🎯 Job Search & Matching

#### Intelligent Job Discovery
- **Multi-Platform Search** across LinkedIn, Indeed, Naukri
- **Real-Time Job Matching** with AI-powered compatibility scoring
- **Advanced Filtering** by location, salary, remote work, job type
- **Job Insights** with market trends and analytics

```typescript
// Job Matching Interface
const JobMatches: React.FC = ({ resumeId }) => {
  const [jobs, setJobs] = useState<JobMatch[]>([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState<JobFilters>({});

  const searchJobs = async (preferences: JobPreferences) => {
    setLoading(true);
    try {
      const response = await findJobMatches(resumeId, preferences);
      setJobs(response.jobs);
      
      // Show job insights
      if (response.insights) {
        showJobInsights(response.insights);
      }
    } catch (error) {
      toast.error('Failed to find job matches');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <JobSearchFilters 
        filters={filters}
        onFiltersChange={setFilters}
        onSearch={searchJobs}
      />
      
      <JobMatchesList 
        jobs={jobs}
        loading={loading}
        onJobSelect={handleJobSelect}
        onJobApply={handleJobApply}
      />
      
      <JobInsightsPanel insights={jobInsights} />
    </div>
  );
};
```

#### Job Results Display
- **Compatibility Scoring** with detailed explanations
- **Company Information** with ratings and reviews
- **Salary Ranges** and job requirements
- **Application Tracking** with status updates

### 📝 Cover Letter Generator

#### AI-Powered Cover Letter Creation
- **Personalized Content** based on resume and job description
- **Multiple Templates** with professional formatting
- **Real-Time Preview** with live editing capabilities
- **Export Options** in PDF and DOCX formats

```typescript
// Cover Letter Generator
const CoverLetterGenerator: React.FC = ({ resumeId, jobDescription }) => {
  const [coverLetter, setCoverLetter] = useState<string>('');
  const [template, setTemplate] = useState<CoverLetterTemplate>('professional');
  const [generating, setGenerating] = useState(false);

  const generateCoverLetter = async () => {
    setGenerating(true);
    try {
      const response = await generateCoverLetter({
        resumeId,
        jobDescription,
        template,
        customization: {
          tone: 'professional',
          length: 'medium',
          focus_areas: ['technical_skills', 'experience']
        }
      });
      
      setCoverLetter(response.content);
      toast.success('Cover letter generated successfully!');
    } catch (error) {
      toast.error('Failed to generate cover letter');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="space-y-4">
        <TemplateSelector 
          selected={template}
          onSelect={setTemplate}
        />
        
        <JobDescriptionInput 
          value={jobDescription}
          onChange={setJobDescription}
        />
        
        <Button 
          onClick={generateCoverLetter}
          disabled={generating}
          className="w-full"
        >
          {generating ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Generating...
            </>
          ) : (
            'Generate Cover Letter'
          )}
        </Button>
      </div>
      
      <CoverLetterPreview 
        content={coverLetter}
        template={template}
        onEdit={setCoverLetter}
      />
    </div>
  );
};
```

### 🤖 Auto-Apply Automation

#### Automated Job Applications
- **Multi-Platform Support** with intelligent platform detection
- **Progress Tracking** with real-time status updates
- **Error Handling** with retry logic and graceful failures
- **Results Dashboard** with detailed application history

```typescript
// Auto-Apply Interface
const AutoApply: React.FC = () => {
  const [session, setSession] = useState<AutoApplySession | null>(null);
  const [jobUrls, setJobUrls] = useState<string[]>([]);
  const [settings, setSettings] = useState<AutoApplySettings>({});

  const startAutoApply = async () => {
    try {
      const response = await startAutoApplySession({
        job_urls: jobUrls,
        resume_id: selectedResumeId,
        settings: {
          max_applications: settings.maxApplications,
          apply_delay_seconds: settings.delaySeconds,
          platforms: settings.enabledPlatforms
        }
      });
      
      setSession(response.data);
      
      // Start polling for progress updates
      startProgressPolling(response.data.session_id);
      
      toast.success('Auto-apply session started!');
    } catch (error) {
      toast.error('Failed to start auto-apply session');
    }
  };

  const startProgressPolling = (sessionId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const status = await getSessionStatus(sessionId);
        setSession(status);
        
        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(pollInterval);
          showSessionResults(status);
        }
      } catch (error) {
        clearInterval(pollInterval);
      }
    }, 2000);
  };

  return (
    <div className="space-y-6">
      <AutoApplySetup
        jobUrls={jobUrls}
        onJobUrlsChange={setJobUrls}
        settings={settings}
        onSettingsChange={setSettings}
        onStart={startAutoApply}
      />
      
      {session && (
        <AutoApplyProgress
          session={session}
          onStop={() => stopSession(session.session_id)}
        />
      )}
      
      <AutoApplyHistory />
    </div>
  );
};
```

### ⏰ Scheduler Management

#### Automated Job Search Scheduling
- **Flexible Scheduling** with daily, weekly, or custom intervals
- **Real-Time Controls** to start, pause, resume operations
- **Progress Monitoring** with live status updates
- **Session History** with detailed results and analytics

```typescript
// Scheduler Controls
const SchedulerControls: React.FC = () => {
  const [status, setStatus] = useState<SchedulerStatus | null>(null);
  const [sessions, setSessions] = useState<SchedulerSession[]>([]);

  const handleSchedulerAction = async (action: 'start' | 'pause' | 'resume') => {
    try {
      let response;
      switch (action) {
        case 'start':
          response = await startScheduler();
          break;
        case 'pause':
          response = await pauseScheduler();
          break;
        case 'resume':
          response = await resumeScheduler();
          break;
      }
      
      setStatus(response.data);
      toast.success(response.message);
      
      // Refresh status and sessions
      await Promise.all([
        fetchSchedulerStatus(),
        fetchSchedulerSessions()
      ]);
    } catch (error) {
      toast.error(`Failed to ${action} scheduler`);
    }
  };

  return (
    <div className="space-y-6">
      <SchedulerStatusCard 
        status={status}
        onAction={handleSchedulerAction}
      />
      
      <SchedulerSessionHistory 
        sessions={sessions}
        onSessionSelect={handleSessionSelect}
      />
      
      <SchedulerAnalytics 
        sessions={sessions}
        status={status}
      />
    </div>
  );
};
```

### 📊 Activity Tracking & Analytics

#### Comprehensive Activity Timeline
- **20+ Activity Types** with detailed categorization
- **Advanced Filtering** by type, date, success status
- **Visual Timeline** with chronological display
- **Analytics Dashboard** with insights and patterns

```typescript
// Activity Logs Interface
const ActivityLogs: React.FC = () => {
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [filters, setFilters] = useState<ActivityLogFilters>({});
  const [stats, setStats] = useState<ActivityStats | null>(null);

  const fetchActivityLogs = async (page = 1, filterParams = {}) => {
    try {
      const response = await getActivityLogs(page, 20, filterParams);
      setLogs(response.logs);
      
      // Fetch statistics
      const statsResponse = await getActivityStats();
      setStats(statsResponse);
    } catch (error) {
      toast.error('Failed to fetch activity logs');
    }
  };

  const handleFilterChange = (newFilters: ActivityLogFilters) => {
    setFilters(newFilters);
    fetchActivityLogs(1, newFilters);
  };

  return (
    <div className="space-y-6">
      <ActivityStatsOverview stats={stats} />
      
      <ActivityLogFilters
        filters={filters}
        onFiltersChange={handleFilterChange}
      />
      
      <ActivityTimeline
        logs={logs}
        onLoadMore={() => fetchActivityLogs(page + 1, filters)}
      />
      
      <ActivityAnalytics stats={stats} />
    </div>
  );
};
```

### 📈 Data Export System

#### Professional Export Generation
- **PDF Reports** with charts, summaries, and professional formatting
- **CSV Data Export** with structured data for analysis
- **Background Processing** with progress tracking
- **Export History** with download management

```typescript
// Export Interface
const ExportLogs: React.FC = () => {
  const [exports, setExports] = useState<ExportRequest[]>([]);
  const [creating, setCreating] = useState(false);

  const createExport = async (exportType: ExportType, format: ExportFormat) => {
    setCreating(true);
    try {
      const response = await createExportRequest({
        export_type: exportType,
        format: format,
        filters: activeFilters,
        options: {
          include_charts: true,
          include_summary: true,
          date_range: selectedDateRange
        }
      });
      
      toast.success('Export request created! Processing in background...');
      
      // Start polling for completion
      pollExportStatus(response.export_id);
      
      // Refresh exports list
      await fetchExports();
    } catch (error) {
      toast.error('Failed to create export');
    } finally {
      setCreating(false);
    }
  };

  const pollExportStatus = (exportId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const status = await getExportStatus(exportId);
        
        if (status.status === 'completed') {
          clearInterval(pollInterval);
          toast.success('Export completed! Ready for download.');
          await fetchExports();
        } else if (status.status === 'failed') {
          clearInterval(pollInterval);
          toast.error('Export failed. Please try again.');
        }
      } catch (error) {
        clearInterval(pollInterval);
      }
    }, 3000);
  };

  return (
    <div className="space-y-6">
      <ExportCreationPanel
        onCreateExport={createExport}
        creating={creating}
      />
      
      <ExportHistoryList
        exports={exports}
        onDownload={handleDownload}
        onDelete={handleDelete}
      />
    </div>
  );
};
```

## 🎨 UI/UX Design System

### Component Library (shadcn/ui)

#### Core Components
```typescript
// Button Component with Variants
<Button variant="default" size="md">
  Primary Action
</Button>

<Button variant="outline" size="sm">
  Secondary Action
</Button>

<Button variant="ghost" size="lg">
  Subtle Action
</Button>

// Card Components
<Card>
  <CardHeader>
    <CardTitle>Title</CardTitle>
    <CardDescription>Description</CardDescription>
  </CardHeader>
  <CardContent>
    Content goes here
  </CardContent>
</Card>

// Form Components
<div className="space-y-4">
  <div>
    <Label htmlFor="email">Email</Label>
    <Input
      id="email"
      type="email"
      placeholder="Enter your email"
      value={email}
      onChange={(e) => setEmail(e.target.value)}
    />
  </div>
  
  <div>
    <Label htmlFor="bio">Bio</Label>
    <Textarea
      id="bio"
      placeholder="Tell us about yourself"
      value={bio}
      onChange={(e) => setBio(e.target.value)}
    />
  </div>
</div>
```

#### Advanced Components
```typescript
// Progress Indicators
<Progress value={uploadProgress} className="w-full" />

// Status Badges
<Badge variant="success">Completed</Badge>
<Badge variant="warning">In Progress</Badge>
<Badge variant="destructive">Failed</Badge>

// Tabbed Interface
<Tabs value={activeTab} onValueChange={setActiveTab}>
  <TabsList>
    <TabsTrigger value="overview">Overview</TabsTrigger>
    <TabsTrigger value="details">Details</TabsTrigger>
  </TabsList>
  <TabsContent value="overview">
    Overview content
  </TabsContent>
  <TabsContent value="details">
    Details content
  </TabsContent>
</Tabs>

// Modal Dialogs
<Dialog open={showDialog} onOpenChange={setShowDialog}>
  <DialogContent>
    <DialogHeader>
      <DialogTitle>Confirm Action</DialogTitle>
      <DialogDescription>
        This action cannot be undone.
      </DialogDescription>
    </DialogHeader>
    <DialogFooter>
      <Button variant="outline" onClick={() => setShowDialog(false)}>
        Cancel
      </Button>
      <Button onClick={handleConfirm}>
        Confirm
      </Button>
    </DialogFooter>
  </DialogContent>
</Dialog>
```

### Responsive Design

#### Mobile-First Approach
```typescript
// Responsive Grid Layouts
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  {items.map(item => (
    <ItemCard key={item.id} item={item} />
  ))}
</div>

// Responsive Navigation
<nav className="hidden md:flex space-x-4">
  {/* Desktop Navigation */}
</nav>

<Sheet>
  <SheetTrigger className="md:hidden">
    <Menu className="h-6 w-6" />
  </SheetTrigger>
  <SheetContent>
    {/* Mobile Navigation */}
  </SheetContent>
</Sheet>

// Responsive Typography
<h1 className="text-2xl md:text-3xl lg:text-4xl font-bold">
  Responsive Heading
</h1>
```

### Dark Mode Implementation

#### Theme Management
```typescript
// Theme Store (Zustand)
interface ThemeState {
  theme: 'light' | 'dark' | 'system';
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
  actualTheme: 'light' | 'dark';
}

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: 'system',
  actualTheme: 'light',
  
  setTheme: (theme) => {
    set({ theme });
    
    if (theme === 'system') {
      const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches
        ? 'dark' 
        : 'light';
      set({ actualTheme: systemTheme });
    } else {
      set({ actualTheme: theme });
    }
    
    // Apply theme to DOM
    document.documentElement.classList.toggle('dark', get().actualTheme === 'dark');
    localStorage.setItem('theme', theme);
  }
}));

// Theme Toggle Component
const DarkModeToggle: React.FC = () => {
  const { theme, setTheme } = useThemeStore();
  
  return (
    <Select value={theme} onValueChange={setTheme}>
      <SelectTrigger className="w-32">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="light">
          <Sun className="mr-2 h-4 w-4" />
          Light
        </SelectItem>
        <SelectItem value="dark">
          <Moon className="mr-2 h-4 w-4" />
          Dark
        </SelectItem>
        <SelectItem value="system">
          <Monitor className="mr-2 h-4 w-4" />
          System
        </SelectItem>
      </SelectContent>
    </Select>
  );
};
```

## 🔧 State Management

### Authentication State (Zustand)
```typescript
interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => void;
  refreshToken: () => Promise<void>;
  updateProfile: (updates: Partial<User>) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      isAuthenticated: false,
      
      login: async (credentials) => {
        try {
          const response = await authApi.login(credentials);
          set({
            user: response.user,
            accessToken: response.access_token,
            isAuthenticated: true
          });
          
          // Setup automatic token refresh
          setupTokenRefresh(response.expires_in);
        } catch (error) {
          throw new Error('Login failed');
        }
      },
      
      logout: () => {
        set({
          user: null,
          accessToken: null,
          isAuthenticated: false
        });
        
        // Clear token refresh timer
        clearTokenRefresh();
      },
      
      refreshToken: async () => {
        try {
          const response = await authApi.refreshToken();
          set({
            accessToken: response.access_token,
            user: response.user
          });
        } catch (error) {
          // Refresh failed, logout user
          get().logout();
        }
      },
      
      updateProfile: (updates) => {
        set(state => ({
          user: state.user ? { ...state.user, ...updates } : null
        }));
      }
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        isAuthenticated: state.isAuthenticated
      })
    }
  )
);
```

### Server State Management (TanStack Query)
```typescript
// React Query Configuration
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 2,
      refetchOnWindowFocus: false,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
    mutations: {
      retry: 1,
    },
  },
});

// Custom Hooks for API Data
export const useResumes = () => {
  return useQuery({
    queryKey: ['resumes'],
    queryFn: resumeApi.getResumes,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
};

export const useResumeInsights = (resumeId: string) => {
  return useQuery({
    queryKey: ['resume-insights', resumeId],
    queryFn: () => resumeApi.getInsights(resumeId),
    enabled: !!resumeId,
    staleTime: 30 * 60 * 1000, // 30 minutes
  });
};

export const useJobMatches = (resumeId: string, preferences: JobPreferences) => {
  return useQuery({
    queryKey: ['job-matches', resumeId, preferences],
    queryFn: () => resumeApi.findJobMatches(resumeId, preferences),
    enabled: !!resumeId && !!preferences,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

// Mutations with Optimistic Updates
export const useUploadResume = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: resumeApi.uploadResume,
    onSuccess: () => {
      // Invalidate and refetch resumes
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
      toast.success('Resume uploaded successfully!');
    },
    onError: (error) => {
      toast.error('Failed to upload resume');
    },
  });
};
```

## 🧪 Testing

### Test Structure
```bash
src/
├── __tests__/                 # Test files
│   ├── components/            # Component tests
│   │   ├── Navigation.test.tsx
│   │   ├── ResumeCard.test.tsx
│   │   └── LoadingSpinner.test.tsx
│   ├── pages/                 # Page tests
│   │   ├── Login.test.tsx
│   │   ├── ResumeUpload.test.tsx
│   │   └── JobMatches.test.tsx
│   ├── api/                   # API client tests
│   │   ├── authApi.test.ts
│   │   ├── resumeApi.test.ts
│   │   └── jobApi.test.ts
│   ├── store/                 # State management tests
│   │   ├── authStore.test.ts
│   │   └── themeStore.test.ts
│   ├── utils/                 # Utility function tests
│   │   ├── validation.test.ts
│   │   └── formatting.test.ts
│   └── setup.ts               # Test setup and configuration
├── __mocks__/                 # Mock files
│   ├── api/                   # API mocks
│   └── data/                  # Test data
└── e2e/                       # End-to-end tests
    ├── auth.spec.ts
    ├── resume-upload.spec.ts
    └── job-matching.spec.ts
```

### Testing Examples
```typescript
// Component Testing with React Testing Library
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ResumeUpload } from '../pages/ResumeUpload';

describe('ResumeUpload', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
  });

  const renderWithProviders = (component: React.ReactElement) => {
    return render(
      <QueryClientProvider client={queryClient}>
        {component}
      </QueryClientProvider>
    );
  };

  test('uploads resume successfully', async () => {
    const mockFile = new File(['resume content'], 'resume.pdf', {
      type: 'application/pdf',
    });

    renderWithProviders(<ResumeUpload />);

    const fileInput = screen.getByLabelText(/upload resume/i);
    fireEvent.change(fileInput, { target: { files: [mockFile] } });

    const uploadButton = screen.getByRole('button', { name: /upload/i });
    fireEvent.click(uploadButton);

    await waitFor(() => {
      expect(screen.getByText(/upload successful/i)).toBeInTheDocument();
    });
  });

  test('shows error for invalid file type', async () => {
    const mockFile = new File(['invalid content'], 'document.txt', {
      type: 'text/plain',
    });

    renderWithProviders(<ResumeUpload />);

    const fileInput = screen.getByLabelText(/upload resume/i);
    fireEvent.change(fileInput, { target: { files: [mockFile] } });

    await waitFor(() => {
      expect(screen.getByText(/invalid file type/i)).toBeInTheDocument();
    });
  });
});

// API Client Testing
import { authApi } from '../api/authApi';
import { mockAxios } from '../__mocks__/axios';

jest.mock('axios');

describe('authApi', () => {
  beforeEach(() => {
    mockAxios.reset();
  });

  test('login returns user data on success', async () => {
    const mockResponse = {
      data: {
        user: { id: '1', email: 'test@example.com' },
        access_token: 'mock-token',
        expires_in: 3600,
      },
    };

    mockAxios.post.mockResolvedValueOnce(mockResponse);

    const result = await authApi.login({
      email: 'test@example.com',
      password: 'password',
    });

    expect(result).toEqual(mockResponse.data);
    expect(mockAxios.post).toHaveBeenCalledWith('/auth/login', {
      email: 'test@example.com',
      password: 'password',
    });
  });

  test('login throws error on failure', async () => {
    mockAxios.post.mockRejectedValueOnce({
      response: { status: 401, data: { detail: 'Invalid credentials' } },
    });

    await expect(
      authApi.login({ email: 'test@example.com', password: 'wrong' })
    ).rejects.toThrow('Invalid credentials');
  });
});

// E2E Testing with Playwright
import { test, expect } from '@playwright/test';

test.describe('Job Matching Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login to the application
    await page.goto('/login');
    await page.fill('[data-testid="email"]', 'test@example.com');
    await page.fill('[data-testid="password"]', 'password');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/dashboard');
  });

  test('finds job matches for uploaded resume', async ({ page }) => {
    // Navigate to resume upload
    await page.goto('/resumes/upload');

    // Upload resume
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles('tests/fixtures/sample-resume.pdf');
    await page.click('[data-testid="upload-button"]');

    // Wait for upload to complete
    await expect(page.locator('[data-testid="upload-success"]')).toBeVisible();

    // Navigate to job matching
    await page.click('[data-testid="find-jobs-button"]');

    // Set preferences
    await page.fill('[data-testid="job-role"]', 'Software Engineer');
    await page.fill('[data-testid="location"]', 'San Francisco');
    await page.click('[data-testid="search-jobs-button"]');

    // Wait for results
    await expect(page.locator('[data-testid="job-results"]')).toBeVisible();
    
    // Verify job cards are displayed
    const jobCards = page.locator('[data-testid="job-card"]');
    await expect(jobCards).toHaveCountGreaterThan(0);

    // Verify job details
    const firstJob = jobCards.first();
    await expect(firstJob.locator('[data-testid="job-title"]')).toBeVisible();
    await expect(firstJob.locator('[data-testid="company-name"]')).toBeVisible();
    await expect(firstJob.locator('[data-testid="fit-score"]')).toBeVisible();
  });
});
```

### Running Tests
```bash
# Unit and Integration Tests
npm run test
npm run test:watch
npm run test:coverage

# E2E Tests
npm run test:e2e
npm run test:e2e:headed

# Visual Regression Tests
npm run test:visual

# All Tests
npm run test:all
```

## 🚀 Build & Deployment

### Development Build
```bash
# Start development server with hot reload
npm run dev

# Development server with specific port
npm run dev -- --port 3000

# Development server with network access
npm run dev -- --host
```

### Production Build
```bash
# Build optimized production bundle
npm run build

# Analyze bundle size
npm run build:analyze

# Preview production build locally
npm run preview
```

### Build Configuration (Vite)
```typescript
// vite.config.ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  
  // Path resolution
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  
  // Build optimization
  build: {
    target: 'es2020',
    outDir: 'dist',
    sourcemap: true,
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom'],
          ui: ['@radix-ui/react-dialog', '@radix-ui/react-tabs'],
          charts: ['recharts'],
        },
      },
    },
  },
  
  // Development server
  server: {
    port: 5173,
    open: true,
    cors: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  
  // Environment variables
  define: {
    __APP_VERSION__: JSON.stringify(process.env.npm_package_version),
  },
});
```

### Docker Deployment
```dockerfile
# Dockerfile
FROM node:18-alpine as builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### Nginx Configuration
```nginx
# nginx.conf
server {
    listen 80;
    server_name localhost;
    root /usr/share/nginx/html;
    index index.html;

    # Handle client-side routing
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API proxy
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Static asset caching
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;
}
```

## 📊 Performance Optimization

### Bundle Optimization
- **Code Splitting** with dynamic imports and lazy loading
- **Tree Shaking** to eliminate unused code
- **Chunk Optimization** for better caching strategies
- **Asset Optimization** with image compression and lazy loading

### Runtime Performance
- **Virtual Scrolling** for large data lists
- **Memoization** with React.memo and useMemo
- **Debounced Inputs** for search and filter operations
- **Background Loading** with prefetching and caching

### Metrics and Monitoring
```typescript
// Performance Monitoring
import { getCLS, getFID, getFCP, getLCP, getTTFB } from 'web-vitals';

// Core Web Vitals tracking
getCLS(console.log);
getFID(console.log);
getFCP(console.log);
getLCP(console.log);
getTTFB(console.log);

// Custom performance metrics
export const trackUserInteraction = (action: string, duration: number) => {
  if (typeof window !== 'undefined' && 'gtag' in window) {
    gtag('event', 'timing_complete', {
      name: action,
      value: duration,
    });
  }
};

// Bundle size analysis
npm run build:analyze
```

## 📞 Support & Contributing

### Development Guidelines
1. **Code Style**: Follow ESLint and Prettier configurations
2. **Component Structure**: Use consistent file and folder organization
3. **Type Safety**: Maintain strict TypeScript usage
4. **Testing**: Write comprehensive tests for new features
5. **Documentation**: Update README and component documentation

### Contributing Workflow
```bash
# 1. Fork the repository
git clone https://github.com/your-username/jobgenie-frontend.git
cd jobgenie-frontend

# 2. Install dependencies
npm install

# 3. Create feature branch
git checkout -b feature/amazing-feature

# 4. Make changes and test
npm run test
npm run lint
npm run type-check

# 5. Commit and push
git commit -m 'Add amazing feature'
git push origin feature/amazing-feature

# 6. Create Pull Request
```

### Code Quality Standards
```bash
# Linting and formatting
npm run lint          # ESLint
npm run lint:fix      # Auto-fix linting issues
npm run format        # Prettier formatting
npm run type-check    # TypeScript type checking

# Pre-commit hooks
npm run pre-commit    # Run all quality checks
```

---

**JobGenie Frontend** - Modern React application powering intelligent job search automation 🚀

*Built with React 18, TypeScript, Tailwind CSS, and modern web technologies* 