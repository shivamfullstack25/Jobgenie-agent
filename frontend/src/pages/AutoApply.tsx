/**
 * Auto-Apply Page for JobGenie.
 * 
 * Comprehensive interface for automated job applications including job management,
 * credentials handling, real-time progress tracking, session management, and
 * detailed results display with professional UI/UX.
 */

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "@/components/ui/use-toast";
import { 
  startAutoApplySession,
  getUserSessions,
  getSessionStatus,
  stopSession,
  getUserSummary,
  validateJobUrls,
  detectJobPlatform,
  estimateCompletionTime,
  formatSessionStatus,
  calculateSuccessRate,
  getStatusColor,
  type AutoApplyRequest,
  type JobApplicationRequest,
  type CredentialsRequest,
  type AutoApplySettings,
  type SessionStatus,
  type SessionSummary,
  type ApplicationResult,
  JobPlatform,
  ApplicationStatus
} from "@/api/autoApplyApi";
import {
  Bot,
  Play,
  Pause,
  Stop,
  Settings,
  Upload,
  Download,
  Eye,
  EyeOff,
  Trash2,
  Plus,
  AlertCircle,
  CheckCircle,
  Clock,
  Briefcase,
  Building,
  MapPin,
  ExternalLink,
  RefreshCw,
  BarChart3,
  Users,
  Target,
  Zap,
  Shield,
  Globe,
  Calendar,
  TrendingUp
} from "lucide-react";
import { cn } from "@/lib/utils";

interface JobEntry {
  id: string;
  title: string;
  company: string;
  location: string;
  url: string;
  description: string;
  platform: JobPlatform;
  salary_range?: string;
  job_type?: string;
  experience_level?: string;
  remote_friendly: boolean;
  custom_cover_letter?: string;
}

export const AutoApply: React.FC = () => {
  const navigate = useNavigate();
  
  // Form state
  const [jobUrls, setJobUrls] = useState<string>("");
  const [parsedJobs, setParsedJobs] = useState<JobEntry[]>([]);
  const [credentials, setCredentials] = useState<CredentialsRequest>({
    email: "",
    password: "",
    platform_specific: {}
  });
  const [settings, setSettings] = useState<AutoApplySettings>({
    max_applications_per_session: 50,
    delay_between_applications: 30,
    skip_already_applied: true,
    generate_custom_cover_letters: true,
    apply_to_similar_jobs: false,
    preferred_job_types: [],
    location_preferences: []
  });
  
  // UI state
  const [activeTab, setActiveTab] = useState<"setup" | "progress" | "history" | "analytics">("setup");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isValidatingUrls, setIsValidatingUrls] = useState(false);
  
  // Session state
  const [currentSession, setCurrentSession] = useState<SessionStatus | null>(null);
  const [sessions, setSessions] = useState<SessionStatus[]>([]);
  const [summary, setSummary] = useState<SessionSummary | null>(null);
  const [refreshInterval, setRefreshInterval] = useState<NodeJS.Timeout | null>(null);

  /**
   * Load user's session history and summary on component mount
   */
  useEffect(() => {
    loadUserData();
    return () => {
      if (refreshInterval) {
        clearInterval(refreshInterval);
      }
    };
  }, []);

  /**
   * Start polling for session updates when there's an active session
   */
  useEffect(() => {
    if (currentSession && currentSession.status === "running") {
      const interval = setInterval(async () => {
        try {
          const updatedSession = await getSessionStatus(currentSession.session_id);
          setCurrentSession(updatedSession);
          
          if (updatedSession.status !== "running") {
            clearInterval(interval);
            setRefreshInterval(null);
            await loadUserData(); // Refresh all data
            
            toast({
              title: "Auto-Apply Session Complete",
              description: `Applied to ${updatedSession.successful_count} out of ${updatedSession.job_count} jobs`,
              variant: updatedSession.successful_count > 0 ? "default" : "destructive"
            });
          }
        } catch (error) {
          console.error("Failed to refresh session status:", error);
        }
      }, 5000); // Poll every 5 seconds
      
      setRefreshInterval(interval);
    }
  }, [currentSession?.session_id, currentSession?.status]);

  /**
   * Load user's sessions and summary data
   */
  const loadUserData = useCallback(async () => {
    try {
      const [sessionsData, summaryData] = await Promise.all([
        getUserSessions(20, 0),
        getUserSummary()
      ]);
      
      setSessions(sessionsData);
      setSummary(summaryData);
      
      // Check for active session
      const activeSession = sessionsData.find(s => s.status === "running");
      if (activeSession) {
        setCurrentSession(activeSession);
        setActiveTab("progress");
      }
    } catch (error) {
      console.error("Failed to load user data:", error);
      toast({
        title: "Failed to load session data",
        description: "Unable to fetch your auto-apply history",
        variant: "destructive"
      });
    }
  }, []);

  /**
   * Parse and validate job URLs
   */
  const handleParseJobs = useCallback(async () => {
    if (!jobUrls.trim()) {
      toast({
        title: "No URLs provided",
        description: "Please enter job URLs to validate",
        variant: "destructive"
      });
      return;
    }

    setIsValidatingUrls(true);
    
    try {
      const urls = jobUrls
        .split("\n")
        .map(url => url.trim())
        .filter(url => url.length > 0);
      
      const validation = await validateJobUrls(urls);
      
      const jobs: JobEntry[] = validation.valid_jobs.map((job, index) => ({
        id: `job_${Date.now()}_${index}`,
        title: job.title || "Job Title (Please Edit)",
        company: job.company || "Company Name (Please Edit)",
        location: "Location (Please Edit)",
        url: job.url,
        description: "Job description will be fetched automatically",
        platform: job.platform,
        remote_friendly: false
      }));
      
      setParsedJobs(jobs);
      
      if (validation.invalid_urls.length > 0) {
        toast({
          title: "Some URLs are invalid",
          description: `${validation.invalid_urls.length} URLs were skipped. Please check the format.`,
          variant: "destructive"
        });
      }
      
      toast({
        title: "Jobs parsed successfully",
        description: `Found ${jobs.length} valid job listings`,
      });
      
    } catch (error: any) {
      toast({
        title: "Failed to parse jobs",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsValidatingUrls(false);
    }
  }, [jobUrls]);

  /**
   * Start auto-apply session
   */
  const handleStartAutoApply = useCallback(async () => {
    // Validation
    if (parsedJobs.length === 0) {
      toast({
        title: "No jobs to apply to",
        description: "Please add and parse job URLs first",
        variant: "destructive"
      });
      return;
    }
    
    if (!credentials.email || !credentials.password) {
      toast({
        title: "Credentials required",
        description: "Please enter your email and password",
        variant: "destructive"
      });
      return;
    }
    
    setIsLoading(true);
    
    try {
      const request: AutoApplyRequest = {
        jobs: parsedJobs.map(job => ({
          id: job.id,
          title: job.title,
          company: job.company,
          location: job.location,
          url: job.url,
          description: job.description,
          platform: job.platform,
          salary_range: job.salary_range,
          job_type: job.job_type,
          experience_level: job.experience_level,
          remote_friendly: job.remote_friendly,
          custom_cover_letter: job.custom_cover_letter
        })),
        credentials,
        settings
      };
      
      const session = await startAutoApplySession(request);
      setCurrentSession(session);
      setActiveTab("progress");
      
      toast({
        title: "Auto-Apply Started",
        description: `Started applying to ${parsedJobs.length} jobs`,
      });
      
    } catch (error: any) {
      toast({
        title: "Failed to start auto-apply",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsLoading(false);
    }
  }, [parsedJobs, credentials, settings]);

  /**
   * Stop current session
   */
  const handleStopSession = useCallback(async () => {
    if (!currentSession) return;
    
    try {
      await stopSession(currentSession.session_id);
      setCurrentSession(prev => prev ? { ...prev, status: "stopped" } : null);
      
      toast({
        title: "Session stopped",
        description: "Auto-apply session has been stopped",
      });
      
    } catch (error: any) {
      toast({
        title: "Failed to stop session",
        description: error.message,
        variant: "destructive"
      });
    }
  }, [currentSession]);

  /**
   * Remove job from list
   */
  const handleRemoveJob = useCallback((jobId: string) => {
    setParsedJobs(prev => prev.filter(job => job.id !== jobId));
  }, []);

  /**
   * Update job details
   */
  const handleUpdateJob = useCallback((jobId: string, updates: Partial<JobEntry>) => {
    setParsedJobs(prev => prev.map(job => 
      job.id === jobId ? { ...job, ...updates } : job
    ));
  }, []);

  /**
   * Calculate estimated time and other metrics
   */
  const estimatedTime = useMemo(() => {
    return estimateCompletionTime(parsedJobs.length, settings);
  }, [parsedJobs.length, settings]);

  /**
   * Get platform icon
   */
  const getPlatformIcon = useCallback((platform: JobPlatform) => {
    switch (platform) {
      case JobPlatform.LINKEDIN:
        return <div className="w-4 h-4 bg-blue-600 rounded" />;
      case JobPlatform.INDEED:
        return <div className="w-4 h-4 bg-blue-500 rounded" />;
      case JobPlatform.GLASSDOOR:
        return <div className="w-4 h-4 bg-green-600 rounded" />;
      default:
        return <Globe className="w-4 h-4" />;
    }
  }, []);

  return (
    <div className="container max-w-7xl mx-auto py-8 px-4">
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
              <Bot className="h-8 w-8 text-blue-600" />
              Auto-Apply Bot
            </h1>
            <p className="text-muted-foreground">
              Automate your job applications with AI-powered precision
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => navigate("/resume/upload")}>
              <Upload className="h-4 w-4 mr-2" />
              Update Resume
            </Button>
            <Button variant="outline" onClick={loadUserData}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>

        {/* Summary Cards */}
        {summary && (
          <div className="grid gap-4 md:grid-cols-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Sessions</CardTitle>
                <BarChart3 className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{summary.total_sessions}</div>
                <p className="text-xs text-muted-foreground">
                  {summary.active_sessions} active
                </p>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Applications</CardTitle>
                <Target className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{summary.total_applications}</div>
                <p className="text-xs text-muted-foreground">
                  {summary.successful_applications} successful
                </p>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
                <TrendingUp className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {(summary.average_success_rate * 100).toFixed(1)}%
                </div>
                <p className="text-xs text-muted-foreground">
                  Overall performance
                </p>
              </CardContent>
            </Card>
            
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Last Session</CardTitle>
                <Calendar className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {summary.last_session_date 
                    ? new Date(summary.last_session_date).toLocaleDateString()
                    : "Never"
                  }
                </div>
                <p className="text-xs text-muted-foreground">
                  Most recent activity
                </p>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Main Content */}
        <Tabs value={activeTab} onValueChange={(value) => setActiveTab(value as any)}>
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="setup">Setup</TabsTrigger>
            <TabsTrigger value="progress" disabled={!currentSession}>
              Progress
              {currentSession && currentSession.status === "running" && (
                <Badge variant="destructive" className="ml-2 text-xs">Live</Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="history">History</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
          </TabsList>

          {/* Setup Tab */}
          <TabsContent value="setup" className="space-y-6">
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Job URLs Input */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Briefcase className="h-5 w-5" />
                    Job URLs
                  </CardTitle>
                  <CardDescription>
                    Paste job URLs (one per line) from supported platforms
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <Textarea
                    placeholder="https://linkedin.com/jobs/view/123456789&#10;https://indeed.com/viewjob?jk=abcdef123&#10;https://glassdoor.com/job/123456"
                    value={jobUrls}
                    onChange={(e) => setJobUrls(e.target.value)}
                    className="min-h-32"
                  />
                  <div className="flex gap-2">
                    <Button 
                      onClick={handleParseJobs} 
                      disabled={isValidatingUrls || !jobUrls.trim()}
                      className="flex-1"
                    >
                      {isValidatingUrls ? (
                        <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <Plus className="h-4 w-4 mr-2" />
                      )}
                      {isValidatingUrls ? "Parsing..." : "Parse Jobs"}
                    </Button>
                    <Button 
                      variant="outline" 
                      onClick={() => setJobUrls("")}
                      disabled={!jobUrls.trim()}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                  
                  {/* Supported Platforms */}
                  <div className="text-sm text-muted-foreground">
                    <p className="font-medium mb-2">Supported Platforms:</p>
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="outline">LinkedIn</Badge>
                      <Badge variant="outline">Indeed</Badge>
                      <Badge variant="outline">Glassdoor</Badge>
                      <Badge variant="outline">Monster</Badge>
                      <Badge variant="outline">ZipRecruiter</Badge>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Credentials */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Shield className="h-5 w-5" />
                    Credentials
                  </CardTitle>
                  <CardDescription>
                    Your login credentials for job platforms
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="email">Email</Label>
                    <Input
                      id="email"
                      type="email"
                      placeholder="your.email@example.com"
                      value={credentials.email}
                      onChange={(e) => setCredentials(prev => ({ ...prev, email: e.target.value }))}
                    />
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="password">Password</Label>
                    <div className="relative">
                      <Input
                        id="password"
                        type={showPassword ? "text" : "password"}
                        placeholder="Your password"
                        value={credentials.password}
                        onChange={(e) => setCredentials(prev => ({ ...prev, password: e.target.value }))}
                      />
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                        onClick={() => setShowPassword(!showPassword)}
                      >
                        {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </Button>
                    </div>
                  </div>
                  
                  <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <div className="flex items-start gap-2">
                      <AlertCircle className="h-4 w-4 text-yellow-600 mt-0.5" />
                      <div className="text-sm text-yellow-800">
                        <p className="font-medium">Security Notice</p>
                        <p>Your credentials are encrypted and used only for automated applications. We recommend using app-specific passwords when available.</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Parsed Jobs List */}
            {parsedJobs.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <Building className="h-5 w-5" />
                      Parsed Jobs ({parsedJobs.length})
                    </span>
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Clock className="h-4 w-4" />
                      Estimated time: {estimatedTime} minutes
                    </div>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-96">
                    <div className="space-y-3">
                      {parsedJobs.map((job, index) => (
                        <div key={job.id} className="p-4 border rounded-lg space-y-3">
                          <div className="flex items-start justify-between">
                            <div className="space-y-1 flex-1">
                              <div className="flex items-center gap-2">
                                {getPlatformIcon(job.platform)}
                                <Input
                                  value={job.title}
                                  onChange={(e) => handleUpdateJob(job.id, { title: e.target.value })}
                                  className="font-medium"
                                  placeholder="Job Title"
                                />
                              </div>
                              <div className="grid gap-2 md:grid-cols-2">
                                <Input
                                  value={job.company}
                                  onChange={(e) => handleUpdateJob(job.id, { company: e.target.value })}
                                  placeholder="Company Name"
                                />
                                <Input
                                  value={job.location}
                                  onChange={(e) => handleUpdateJob(job.id, { location: e.target.value })}
                                  placeholder="Location"
                                />
                              </div>
                              <div className="flex items-center gap-2">
                                <Badge variant="outline">{job.platform}</Badge>
                                <a 
                                  href={job.url} 
                                  target="_blank" 
                                  rel="noopener noreferrer"
                                  className="text-xs text-blue-600 hover:underline flex items-center gap-1"
                                >
                                  View Job <ExternalLink className="h-3 w-3" />
                                </a>
                              </div>
                            </div>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleRemoveJob(job.id)}
                              className="ml-2"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            )}

            {/* Settings and Start Button */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="h-5 w-5" />
                  Auto-Apply Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="skip-applied">Skip already applied jobs</Label>
                    <Switch
                      id="skip-applied"
                      checked={settings.skip_already_applied}
                      onCheckedChange={(checked) => 
                        setSettings(prev => ({ ...prev, skip_already_applied: checked }))
                      }
                    />
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <Label htmlFor="custom-letters">Generate custom cover letters</Label>
                    <Switch
                      id="custom-letters"
                      checked={settings.generate_custom_cover_letters}
                      onCheckedChange={(checked) => 
                        setSettings(prev => ({ ...prev, generate_custom_cover_letters: checked }))
                      }
                    />
                  </div>
                </div>
                
                <div className="flex gap-4">
                  <div className="flex-1">
                    <Label htmlFor="delay">Delay between applications (seconds)</Label>
                    <Input
                      id="delay"
                      type="number"
                      min="10"
                      max="300"
                      value={settings.delay_between_applications}
                      onChange={(e) => 
                        setSettings(prev => ({ 
                          ...prev, 
                          delay_between_applications: parseInt(e.target.value) || 30 
                        }))
                      }
                    />
                  </div>
                  
                  <div className="flex-1">
                    <Label htmlFor="max-apps">Max applications per session</Label>
                    <Input
                      id="max-apps"
                      type="number"
                      min="1"
                      max="50"
                      value={settings.max_applications_per_session}
                      onChange={(e) => 
                        setSettings(prev => ({ 
                          ...prev, 
                          max_applications_per_session: parseInt(e.target.value) || 50 
                        }))
                      }
                    />
                  </div>
                </div>
                
                <Separator />
                
                <div className="flex gap-4">
                  <Button
                    onClick={handleStartAutoApply}
                    disabled={isLoading || parsedJobs.length === 0 || !credentials.email || !credentials.password}
                    className="flex-1"
                    size="lg"
                  >
                    {isLoading ? (
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <Play className="h-4 w-4 mr-2" />
                    )}
                    {isLoading ? "Starting..." : `Start Auto-Apply (${parsedJobs.length} jobs)`}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Progress Tab */}
          <TabsContent value="progress" className="space-y-6">
            {currentSession ? (
              <>
                {/* Session Header */}
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle className="flex items-center gap-2">
                          <Zap className="h-5 w-5" />
                          Auto-Apply Session
                          <Badge variant={currentSession.status === "running" ? "default" : "secondary"}>
                            {formatSessionStatus(currentSession.status)}
                          </Badge>
                        </CardTitle>
                        <CardDescription>
                          Session started {new Date(currentSession.started_at).toLocaleString()}
                        </CardDescription>
                      </div>
                      {currentSession.status === "running" && (
                        <Button variant="destructive" onClick={handleStopSession}>
                          <Stop className="h-4 w-4 mr-2" />
                          Stop Session
                        </Button>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {/* Progress Bar */}
                      <div className="space-y-2">
                        <div className="flex justify-between text-sm">
                          <span>Progress</span>
                          <span>{currentSession.completed_count} / {currentSession.job_count}</span>
                        </div>
                        <Progress 
                          value={(currentSession.completed_count / currentSession.job_count) * 100} 
                          className="h-2"
                        />
                      </div>
                      
                      {/* Stats */}
                      <div className="grid gap-4 md:grid-cols-4">
                        <div className="text-center">
                          <div className="text-2xl font-bold text-green-600">{currentSession.successful_count}</div>
                          <div className="text-sm text-muted-foreground">Applied</div>
                        </div>
                        <div className="text-center">
                          <div className="text-2xl font-bold text-red-600">{currentSession.failed_count}</div>
                          <div className="text-sm text-muted-foreground">Failed</div>
                        </div>
                        <div className="text-center">
                          <div className="text-2xl font-bold text-yellow-600">{currentSession.skipped_count}</div>
                          <div className="text-sm text-muted-foreground">Skipped</div>
                        </div>
                        <div className="text-center">
                          <div className="text-2xl font-bold text-blue-600">
                            {calculateSuccessRate(currentSession)}%
                          </div>
                          <div className="text-sm text-muted-foreground">Success Rate</div>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Results List */}
                {currentSession.results.length > 0 && (
                  <Card>
                    <CardHeader>
                      <CardTitle>Application Results</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <ScrollArea className="h-96">
                        <div className="space-y-3">
                          {currentSession.results.map((result, index) => (
                            <div key={result.job_id} className="p-3 border rounded-lg">
                              <div className="flex items-center justify-between">
                                <div className="space-y-1">
                                  <div className="flex items-center gap-2">
                                    <span className="font-medium">{result.job_title}</span>
                                    <Badge variant="outline">{result.platform}</Badge>
                                  </div>
                                  <div className="text-sm text-muted-foreground">
                                    {result.company}
                                  </div>
                                  {result.error_message && (
                                    <div className="text-sm text-red-600">
                                      {result.error_message}
                                    </div>
                                  )}
                                </div>
                                <div className="text-right">
                                  <Badge 
                                    variant={result.status === ApplicationStatus.APPLIED ? "default" : "secondary"}
                                    className={getStatusColor(result.status)}
                                  >
                                    {result.status}
                                  </Badge>
                                  {result.applied_at && (
                                    <div className="text-xs text-muted-foreground mt-1">
                                      {new Date(result.applied_at).toLocaleTimeString()}
                                    </div>
                                  )}
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </ScrollArea>
                    </CardContent>
                  </Card>
                )}
              </>
            ) : (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center space-y-4">
                    <Bot className="h-12 w-12 text-muted-foreground mx-auto" />
                    <div className="space-y-2">
                      <h3 className="text-lg font-semibold">No Active Session</h3>
                      <p className="text-muted-foreground">
                        Start an auto-apply session to track progress here
                      </p>
                    </div>
                    <Button onClick={() => setActiveTab("setup")}>
                      Go to Setup
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* History Tab */}
          <TabsContent value="history" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Session History</CardTitle>
                <CardDescription>
                  Your previous auto-apply sessions and results
                </CardDescription>
              </CardHeader>
              <CardContent>
                {sessions.length > 0 ? (
                  <ScrollArea className="h-96">
                    <div className="space-y-4">
                      {sessions.map((session) => (
                        <div key={session.session_id} className="p-4 border rounded-lg">
                          <div className="flex items-center justify-between mb-3">
                            <div>
                              <div className="font-medium">
                                Session {session.session_id.slice(0, 8)}
                              </div>
                              <div className="text-sm text-muted-foreground">
                                {new Date(session.started_at).toLocaleString()}
                              </div>
                            </div>
                            <Badge variant={session.status === "completed" ? "default" : "secondary"}>
                              {formatSessionStatus(session.status)}
                            </Badge>
                          </div>
                          
                          <div className="grid gap-2 md:grid-cols-4 text-sm">
                            <div>
                              <span className="text-muted-foreground">Total: </span>
                              <span className="font-medium">{session.job_count}</span>
                            </div>
                            <div>
                              <span className="text-muted-foreground">Applied: </span>
                              <span className="font-medium text-green-600">{session.successful_count}</span>
                            </div>
                            <div>
                              <span className="text-muted-foreground">Failed: </span>
                              <span className="font-medium text-red-600">{session.failed_count}</span>
                            </div>
                            <div>
                              <span className="text-muted-foreground">Success Rate: </span>
                              <span className="font-medium">{calculateSuccessRate(session)}%</span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                ) : (
                  <div className="text-center py-8">
                    <BarChart3 className="h-12 w-12 text-muted-foreground mx-auto" />
                    <p className="text-muted-foreground mt-2">No sessions found</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Analytics Tab */}
          <TabsContent value="analytics" className="space-y-6">
            <Card>
              <CardContent className="py-12">
                <div className="text-center space-y-4">
                  <BarChart3 className="h-12 w-12 text-muted-foreground mx-auto" />
                  <div className="space-y-2">
                    <h3 className="text-lg font-semibold">Advanced Analytics</h3>
                    <p className="text-muted-foreground">
                      Detailed analytics and insights will be available soon
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}; 