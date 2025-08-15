/**
 * Scheduler Settings Page for JobGenie.
 * 
 * Comprehensive interface for managing autonomous job application scheduling including
 * preferences configuration, session monitoring, insights analytics, and system controls.
 */

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Textarea } from "@/components/ui/textarea";
import { Checkbox } from "@/components/ui/checkbox";
import { toast } from "@/components/ui/use-toast";
import {
  enableScheduler,
  disableScheduler,
  updateSchedulerPreferences,
  getSchedulerStatus,
  runSchedulerNow,
  getUserSessions,
  getUserInsights,
  getTaskStatus,
  cancelTask,
  pollTaskStatus,
  formatSchedulerPreferences,
  calculateNextRun,
  validateSchedulerPreferences,
  getDefaultSchedulerPreferences,
  formatSessionInfo,
  getStatusColor,
  type SchedulerPreferences,
  type SchedulerStatus,
  type SessionInfo,
  type SchedulerInsights,
  type TaskStatus
} from "@/api/schedulerApi";
import {
  Bot,
  Calendar,
  Clock,
  Settings,
  Play,
  Pause,
  TrendingUp,
  BarChart3,
  Zap,
  AlertCircle,
  CheckCircle,
  RefreshCw,
  Users,
  Target,
  MapPin,
  Briefcase,
  Shield,
  Eye,
  EyeOff,
  Save,
  RotateCcw,
  Activity,
  Calendar as CalendarIcon,
  Globe,
  Building,
  DollarSign,
  Home,
  Lightbulb,
  TrendingDown,
  Award,
  Workflow
} from "lucide-react";
import { cn } from "@/lib/utils";

export const SchedulerSettings: React.FC = () => {
  const navigate = useNavigate();
  
  // State management
  const [schedulerStatus, setSchedulerStatus] = useState<SchedulerStatus | null>(null);
  const [preferences, setPreferences] = useState<SchedulerPreferences>(getDefaultSchedulerPreferences());
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [insights, setInsights] = useState<SchedulerInsights | null>(null);
  const [currentTask, setCurrentTask] = useState<TaskStatus | null>(null);
  
  // UI state
  const [activeTab, setActiveTab] = useState<"overview" | "preferences" | "sessions" | "insights">("overview");
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [showCredentials, setShowCredentials] = useState(false);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  
  // Form state
  const [formPreferences, setFormPreferences] = useState<SchedulerPreferences>(getDefaultSchedulerPreferences());
  const [validationErrors, setValidationErrors] = useState<string[]>([]);

  /**
   * Load initial data on component mount
   */
  useEffect(() => {
    loadSchedulerData();
  }, []);

  /**
   * Track unsaved changes
   */
  useEffect(() => {
    if (schedulerStatus?.preferences) {
      const hasChanges = JSON.stringify(formPreferences) !== JSON.stringify(schedulerStatus.preferences);
      setHasUnsavedChanges(hasChanges);
    }
  }, [formPreferences, schedulerStatus]);

  /**
   * Load all scheduler-related data
   */
  const loadSchedulerData = useCallback(async () => {
    setIsLoading(true);
    
    try {
      const [statusData, sessionsData] = await Promise.all([
        getSchedulerStatus(),
        getUserSessions(10, 0)
      ]);
      
      setSchedulerStatus(statusData);
      setSessions(sessionsData);
      
      // Set form preferences from current status
      if (statusData.preferences) {
        setPreferences(statusData.preferences);
        setFormPreferences(statusData.preferences);
      }
      
      // Load insights if scheduler is enabled
      if (statusData.enabled) {
        try {
          const insightsData = await getUserInsights(30);
          setInsights(insightsData);
        } catch (error) {
          console.log("No insights data available yet");
        }
      }
      
    } catch (error: any) {
      toast({
        title: "Failed to load scheduler data",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Handle enabling the scheduler
   */
  const handleEnableScheduler = useCallback(async () => {
    // Validate preferences first
    const validation = validateSchedulerPreferences(formPreferences);
    if (!validation.valid) {
      setValidationErrors(validation.errors);
      toast({
        title: "Invalid preferences",
        description: "Please fix the errors before enabling the scheduler",
        variant: "destructive"
      });
      return;
    }
    
    setIsSaving(true);
    
    try {
      const enabledPreferences = { ...formPreferences, auto_scheduler_enabled: true };
      const result = await enableScheduler(enabledPreferences);
      
      setSchedulerStatus(result);
      setPreferences(enabledPreferences);
      setHasUnsavedChanges(false);
      setValidationErrors([]);
      
      toast({
        title: "Scheduler enabled!",
        description: `Your next job search is scheduled for ${new Date(result.next_run || '').toLocaleString()}`,
      });
      
      // Reload data to get updated statistics
      await loadSchedulerData();
      
    } catch (error: any) {
      toast({
        title: "Failed to enable scheduler",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsSaving(false);
    }
  }, [formPreferences, loadSchedulerData]);

  /**
   * Handle disabling the scheduler
   */
  const handleDisableScheduler = useCallback(async () => {
    setIsSaving(true);
    
    try {
      await disableScheduler();
      
      // Update local state
      const updatedStatus = { ...schedulerStatus!, enabled: false, next_run: undefined };
      setSchedulerStatus(updatedStatus);
      
      // Update preferences
      const disabledPreferences = { ...formPreferences, auto_scheduler_enabled: false };
      setPreferences(disabledPreferences);
      setFormPreferences(disabledPreferences);
      setHasUnsavedChanges(false);
      
      toast({
        title: "Scheduler disabled",
        description: "Automatic job applications have been stopped",
      });
      
    } catch (error: any) {
      toast({
        title: "Failed to disable scheduler",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsSaving(false);
    }
  }, [schedulerStatus, formPreferences]);

  /**
   * Handle saving preferences
   */
  const handleSavePreferences = useCallback(async () => {
    // Validate preferences
    const validation = validateSchedulerPreferences(formPreferences);
    if (!validation.valid) {
      setValidationErrors(validation.errors);
      toast({
        title: "Invalid preferences",
        description: "Please fix the errors before saving",
        variant: "destructive"
      });
      return;
    }
    
    setIsSaving(true);
    
    try {
      const result = await updateSchedulerPreferences(formPreferences);
      
      setSchedulerStatus(result);
      setPreferences(formPreferences);
      setHasUnsavedChanges(false);
      setValidationErrors([]);
      
      toast({
        title: "Preferences saved",
        description: "Your scheduler preferences have been updated",
      });
      
    } catch (error: any) {
      toast({
        title: "Failed to save preferences",
        description: error.message,
        variant: "destructive"
      });
    } finally {
      setIsSaving(false);
    }
  }, [formPreferences]);

  /**
   * Handle running scheduler manually
   */
  const handleRunNow = useCallback(async () => {
    if (!schedulerStatus?.enabled) {
      toast({
        title: "Scheduler not enabled",
        description: "Enable the scheduler first before running manually",
        variant: "destructive"
      });
      return;
    }
    
    setIsRunning(true);
    
    try {
      const result = await runSchedulerNow(formPreferences.max_daily_applications);
      
      toast({
        title: "Manual run started",
        description: "Your job search is running in the background",
      });
      
      // Poll task status
      pollTaskStatus(result.task_id, (status) => {
        setCurrentTask(status);
      }).then((finalStatus) => {
        setCurrentTask(finalStatus);
        setIsRunning(false);
        
        if (finalStatus.status === 'SUCCESS') {
          toast({
            title: "Job search completed",
            description: "Check your sessions tab for results",
          });
          // Reload sessions
          loadSchedulerData();
        } else {
          toast({
            title: "Job search failed",
            description: finalStatus.traceback || "An error occurred during the job search",
            variant: "destructive"
          });
        }
      }).catch((error) => {
        setIsRunning(false);
        toast({
          title: "Task monitoring failed",
          description: error.message,
          variant: "destructive"
        });
      });
      
    } catch (error: any) {
      setIsRunning(false);
      toast({
        title: "Failed to start manual run",
        description: error.message,
        variant: "destructive"
      });
    }
  }, [schedulerStatus, formPreferences, loadSchedulerData]);

  /**
   * Update form preferences
   */
  const updateFormPreferences = useCallback((updates: Partial<SchedulerPreferences>) => {
    setFormPreferences(prev => ({ ...prev, ...updates }));
  }, []);

  /**
   * Reset form to current preferences
   */
  const resetForm = useCallback(() => {
    setFormPreferences(preferences);
    setValidationErrors([]);
    setHasUnsavedChanges(false);
  }, [preferences]);

  /**
   * Calculate estimated metrics
   */
  const estimatedMetrics = useMemo(() => {
    const searchDaysPerWeek = formPreferences.search_days.length;
    const applicationsPerWeek = searchDaysPerWeek * formPreferences.max_daily_applications;
    const applicationsPerMonth = applicationsPerWeek * 4.33; // Average weeks per month
    
    return {
      applicationsPerWeek,
      applicationsPerMonth: Math.round(applicationsPerMonth),
      searchFrequency: searchDaysPerWeek === 7 ? "Daily" : `${searchDaysPerWeek} days/week`
    };
  }, [formPreferences]);

  /**
   * Format next run time
   */
  const nextRunFormatted = useMemo(() => {
    if (!schedulerStatus?.next_run) return null;
    
    const nextRun = new Date(schedulerStatus.next_run);
    const now = new Date();
    const diffHours = Math.ceil((nextRun.getTime() - now.getTime()) / (1000 * 60 * 60));
    
    if (diffHours < 24) {
      return `In ${diffHours} hours`;
    } else {
      const diffDays = Math.ceil(diffHours / 24);
      return `In ${diffDays} days`;
    }
  }, [schedulerStatus?.next_run]);

  if (isLoading) {
    return (
      <div className="container max-w-6xl mx-auto py-8 px-4">
        <div className="flex items-center justify-center min-h-96">
          <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      </div>
    );
  }

  return (
    <div className="container max-w-6xl mx-auto py-8 px-4">
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
              <Bot className="h-8 w-8 text-blue-600" />
              Scheduler Settings
            </h1>
            <p className="text-muted-foreground">
              Configure autonomous job application scheduling
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => navigate("/auto-apply")}>
              <Workflow className="h-4 w-4 mr-2" />
              Manual Apply
            </Button>
            <Button variant="outline" onClick={loadSchedulerData}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>

        {/* Status Cards */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Scheduler Status</CardTitle>
              <Activity className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-2">
                <Badge 
                  variant={schedulerStatus?.enabled ? "default" : "secondary"}
                  className={schedulerStatus?.enabled ? "bg-green-600" : ""}
                >
                  {schedulerStatus?.enabled ? "Enabled" : "Disabled"}
                </Badge>
                {schedulerStatus?.enabled && nextRunFormatted && (
                  <span className="text-sm text-muted-foreground">
                    {nextRunFormatted}
                  </span>
                )}
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Applications</CardTitle>
              <Target className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{schedulerStatus?.total_applications || 0}</div>
              <p className="text-xs text-muted-foreground">
                {schedulerStatus?.total_jobs_found || 0} jobs found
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
                {schedulerStatus?.success_rate.toFixed(1) || 0}%
              </div>
              <p className="text-xs text-muted-foreground">
                Overall performance
              </p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Estimated Monthly</CardTitle>
              <CalendarIcon className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {estimatedMetrics.applicationsPerMonth}
              </div>
              <p className="text-xs text-muted-foreground">
                Applications at current settings
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Unsaved Changes Alert */}
        {hasUnsavedChanges && (
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              You have unsaved changes. Save your preferences to apply them.
              <div className="flex gap-2 mt-2">
                <Button size="sm" onClick={handleSavePreferences} disabled={isSaving}>
                  <Save className="h-4 w-4 mr-2" />
                  Save Changes
                </Button>
                <Button size="sm" variant="outline" onClick={resetForm}>
                  <RotateCcw className="h-4 w-4 mr-2" />
                  Reset
                </Button>
              </div>
            </AlertDescription>
          </Alert>
        )}

        {/* Validation Errors */}
        {validationErrors.length > 0 && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              <div className="space-y-1">
                <p className="font-medium">Please fix the following errors:</p>
                <ul className="list-disc list-inside">
                  {validationErrors.map((error, index) => (
                    <li key={index}>{error}</li>
                  ))}
                </ul>
              </div>
            </AlertDescription>
          </Alert>
        )}

        {/* Main Content */}
        <Tabs value={activeTab} onValueChange={(value) => setActiveTab(value as any)}>
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="preferences">Preferences</TabsTrigger>
            <TabsTrigger value="sessions">Sessions</TabsTrigger>
            <TabsTrigger value="insights">Insights</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-6">
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Quick Actions */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Zap className="h-5 w-5" />
                    Quick Actions
                  </CardTitle>
                  <CardDescription>
                    Manage your scheduler and run manual searches
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex gap-2">
                    {!schedulerStatus?.enabled ? (
                      <Button 
                        onClick={handleEnableScheduler} 
                        disabled={isSaving}
                        className="flex-1"
                      >
                        {isSaving ? (
                          <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                        ) : (
                          <Play className="h-4 w-4 mr-2" />
                        )}
                        Enable Scheduler
                      </Button>
                    ) : (
                      <Button 
                        variant="destructive"
                        onClick={handleDisableScheduler} 
                        disabled={isSaving}
                        className="flex-1"
                      >
                        {isSaving ? (
                          <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                        ) : (
                          <Pause className="h-4 w-4 mr-2" />
                        )}
                        Disable Scheduler
                      </Button>
                    )}
                    
                    <Button 
                      variant="outline"
                      onClick={handleRunNow} 
                      disabled={isRunning || !schedulerStatus?.enabled}
                    >
                      {isRunning ? (
                        <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <Play className="h-4 w-4 mr-2" />
                      )}
                      Run Now
                    </Button>
                  </div>
                  
                  {schedulerStatus?.enabled && schedulerStatus.next_run && (
                    <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                      <div className="flex items-center gap-2 text-blue-800">
                        <Clock className="h-4 w-4" />
                        <span className="font-medium">Next Search:</span>
                        <span>{new Date(schedulerStatus.next_run).toLocaleString()}</span>
                      </div>
                    </div>
                  )}
                  
                  {currentTask && isRunning && (
                    <div className="p-3 bg-gray-50 border rounded-lg">
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium">Current Task:</span>
                        <Badge variant="outline">{currentTask.status}</Badge>
                      </div>
                      {currentTask.status === 'PENDING' && (
                        <Progress value={25} className="h-2" />
                      )}
                      {currentTask.status === 'PROGRESS' && (
                        <Progress value={75} className="h-2" />
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Current Settings Summary */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Settings className="h-5 w-5" />
                    Current Settings
                  </CardTitle>
                  <CardDescription>
                    Summary of your scheduler configuration
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {schedulerStatus?.preferences ? (
                    <>
                      <div className="grid gap-3 text-sm">
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Search Time:</span>
                          <span className="font-medium">
                            {formatSchedulerPreferences(schedulerStatus.preferences).searchTime}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Search Days:</span>
                          <span className="font-medium">
                            {formatSchedulerPreferences(schedulerStatus.preferences).searchDays}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Max Applications:</span>
                          <span className="font-medium">
                            {formatSchedulerPreferences(schedulerStatus.preferences).maxApplications}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Keywords:</span>
                          <span className="font-medium truncate max-w-32">
                            {formatSchedulerPreferences(schedulerStatus.preferences).keywords}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Locations:</span>
                          <span className="font-medium truncate max-w-32">
                            {formatSchedulerPreferences(schedulerStatus.preferences).locations}
                          </span>
                        </div>
                      </div>
                    </>
                  ) : (
                    <p className="text-muted-foreground">No preferences configured yet</p>
                  )}
                  
                  <Separator />
                  
                  <div className="text-sm space-y-2">
                    <h4 className="font-medium">Estimated Activity:</h4>
                    <div className="grid gap-1 text-muted-foreground">
                      <div>• {estimatedMetrics.applicationsPerWeek} applications/week</div>
                      <div>• {estimatedMetrics.applicationsPerMonth} applications/month</div>
                      <div>• {estimatedMetrics.searchFrequency} search frequency</div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Recent Activity */}
            {sessions.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Activity className="h-5 w-5" />
                    Recent Sessions
                  </CardTitle>
                  <CardDescription>
                    Your latest scheduler activity
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {sessions.slice(0, 3).map((session) => {
                      const formatted = formatSessionInfo(session);
                      return (
                        <div key={session.session_id} className="flex items-center justify-between p-3 border rounded-lg">
                          <div className="space-y-1">
                            <div className="font-medium">{formatted.summary}</div>
                            <div className="text-sm text-muted-foreground">
                              {new Date(session.started_at).toLocaleString()} • {formatted.duration}
                            </div>
                          </div>
                          <div className="text-right">
                            <Badge 
                              variant="outline"
                              className={getStatusColor(session.status)}
                            >
                              {formatted.status}
                            </Badge>
                            <div className="text-sm text-muted-foreground mt-1">
                              {session.success_rate.toFixed(1)}% success
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Preferences Tab */}
          <TabsContent value="preferences" className="space-y-6">
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Schedule Settings */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Calendar className="h-5 w-5" />
                    Schedule Settings
                  </CardTitle>
                  <CardDescription>
                    Configure when your scheduler runs
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="search-hour">Search Time (UTC)</Label>
                    <Select
                      value={formPreferences.preferred_search_hour.toString()}
                      onValueChange={(value) => 
                        updateFormPreferences({ preferred_search_hour: parseInt(value) })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {Array.from({ length: 24 }, (_, i) => (
                          <SelectItem key={i} value={i.toString()}>
                            {new Date(0, 0, 0, i).toLocaleTimeString([], { 
                              hour: '2-digit', 
                              minute: '2-digit',
                              hour12: true 
                            })} UTC
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div className="space-y-2">
                    <Label>Search Days</Label>
                    <div className="grid grid-cols-4 gap-2">
                      {[
                        { value: 0, label: 'Sun' },
                        { value: 1, label: 'Mon' },
                        { value: 2, label: 'Tue' },
                        { value: 3, label: 'Wed' },
                        { value: 4, label: 'Thu' },
                        { value: 5, label: 'Fri' },
                        { value: 6, label: 'Sat' }
                      ].map((day) => (
                        <div key={day.value} className="flex items-center space-x-2">
                          <Checkbox
                            id={`day-${day.value}`}
                            checked={formPreferences.search_days.includes(day.value)}
                            onCheckedChange={(checked) => {
                              const newDays = checked
                                ? [...formPreferences.search_days, day.value]
                                : formPreferences.search_days.filter(d => d !== day.value);
                              updateFormPreferences({ search_days: newDays.sort() });
                            }}
                          />
                          <Label htmlFor={`day-${day.value}`} className="text-sm">
                            {day.label}
                          </Label>
                        </div>
                      ))}
                    </div>
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="max-applications">Max Daily Applications</Label>
                    <Input
                      id="max-applications"
                      type="number"
                      min="1"
                      max="50"
                      value={formPreferences.max_daily_applications}
                      onChange={(e) => 
                        updateFormPreferences({ 
                          max_daily_applications: parseInt(e.target.value) || 1 
                        })
                      }
                    />
                    <p className="text-xs text-muted-foreground">
                      Maximum number of job applications per day (1-50)
                    </p>
                  </div>
                </CardContent>
              </Card>

              {/* Job Preferences */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Briefcase className="h-5 w-5" />
                    Job Preferences
                  </CardTitle>
                  <CardDescription>
                    Define what jobs you're looking for
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="keywords">Job Keywords</Label>
                    <Textarea
                      id="keywords"
                      placeholder="React, TypeScript, Frontend Developer..."
                      value={formPreferences.job_keywords.join(', ')}
                      onChange={(e) => 
                        updateFormPreferences({ 
                          job_keywords: e.target.value.split(',').map(k => k.trim()).filter(k => k) 
                        })
                      }
                      rows={3}
                    />
                    <p className="text-xs text-muted-foreground">
                      Comma-separated keywords to search for
                    </p>
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="locations">Preferred Locations</Label>
                    <Textarea
                      id="locations"
                      placeholder="New York, San Francisco, Remote..."
                      value={formPreferences.preferred_locations.join(', ')}
                      onChange={(e) => 
                        updateFormPreferences({ 
                          preferred_locations: e.target.value.split(',').map(l => l.trim()).filter(l => l) 
                        })
                      }
                      rows={2}
                    />
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="job-types">Job Types</Label>
                    <Textarea
                      id="job-types"
                      placeholder="Full-time, Part-time, Contract..."
                      value={formPreferences.preferred_job_types.join(', ')}
                      onChange={(e) => 
                        updateFormPreferences({ 
                          preferred_job_types: e.target.value.split(',').map(t => t.trim()).filter(t => t) 
                        })
                      }
                      rows={2}
                    />
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <Checkbox
                      id="remote-only"
                      checked={formPreferences.remote_only}
                      onCheckedChange={(checked) => 
                        updateFormPreferences({ remote_only: checked as boolean })
                      }
                    />
                    <Label htmlFor="remote-only">Remote jobs only</Label>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Platform Credentials */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  Platform Credentials
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowCredentials(!showCredentials)}
                  >
                    {showCredentials ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </CardTitle>
                <CardDescription>
                  Secure credentials for job platforms (encrypted and stored safely)
                </CardDescription>
              </CardHeader>
              <CardContent>
                {showCredentials ? (
                  <div className="space-y-4">
                    {['linkedin', 'indeed', 'glassdoor'].map((platform) => (
                      <div key={platform} className="space-y-2">
                        <Label htmlFor={`${platform}-email`} className="capitalize">
                          {platform} Email
                        </Label>
                        <Input
                          id={`${platform}-email`}
                          type="email"
                          placeholder={`Your ${platform} email`}
                          value={formPreferences.platform_credentials[platform] || ''}
                          onChange={(e) => 
                            updateFormPreferences({
                              platform_credentials: {
                                ...formPreferences.platform_credentials,
                                [platform]: e.target.value
                              }
                            })
                          }
                        />
                      </div>
                    ))}
                    
                    <Alert>
                      <Shield className="h-4 w-4" />
                      <AlertDescription>
                        Credentials are encrypted and used only for automated applications. 
                        We recommend using app-specific passwords when available.
                      </AlertDescription>
                    </Alert>
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <Shield className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <p className="text-muted-foreground">
                      Click the eye icon to view and edit platform credentials
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Save Button */}
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={resetForm} disabled={!hasUnsavedChanges}>
                <RotateCcw className="h-4 w-4 mr-2" />
                Reset
              </Button>
              <Button 
                onClick={handleSavePreferences} 
                disabled={isSaving || !hasUnsavedChanges}
              >
                {isSaving ? (
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Save className="h-4 w-4 mr-2" />
                )}
                Save Preferences
              </Button>
            </div>
          </TabsContent>

          {/* Sessions Tab */}
          <TabsContent value="sessions" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Session History</CardTitle>
                <CardDescription>
                  Detailed history of your automated job searches
                </CardDescription>
              </CardHeader>
              <CardContent>
                {sessions.length > 0 ? (
                  <ScrollArea className="h-96">
                    <div className="space-y-4">
                      {sessions.map((session) => {
                        const formatted = formatSessionInfo(session);
                        return (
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
                              <Badge 
                                variant="outline"
                                className={getStatusColor(session.status)}
                              >
                                {formatted.status}
                              </Badge>
                            </div>
                            
                            <div className="grid gap-2 md:grid-cols-4 text-sm">
                              <div>
                                <span className="text-muted-foreground">Found: </span>
                                <span className="font-medium">{session.jobs_found}</span>
                              </div>
                              <div>
                                <span className="text-muted-foreground">Applied: </span>
                                <span className="font-medium text-green-600">{session.jobs_applied}</span>
                              </div>
                              <div>
                                <span className="text-muted-foreground">Failed: </span>
                                <span className="font-medium text-red-600">{session.jobs_failed}</span>
                              </div>
                              <div>
                                <span className="text-muted-foreground">Success Rate: </span>
                                <span className="font-medium">{session.success_rate.toFixed(1)}%</span>
                              </div>
                            </div>
                            
                            <div className="mt-3">
                              <div className="text-sm text-muted-foreground mb-1">
                                Progress: {session.jobs_applied + session.jobs_failed} / {session.jobs_found}
                              </div>
                              <Progress 
                                value={session.jobs_found > 0 ? ((session.jobs_applied + session.jobs_failed) / session.jobs_found) * 100 : 0} 
                                className="h-2"
                              />
                            </div>
                            
                            {session.error_message && (
                              <div className="mt-3 p-2 bg-red-50 border border-red-200 rounded text-sm text-red-600">
                                {session.error_message}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                ) : (
                  <div className="text-center py-8">
                    <Activity className="h-12 w-12 text-muted-foreground mx-auto" />
                    <p className="text-muted-foreground mt-2">No sessions found</p>
                    <p className="text-sm text-muted-foreground">Enable the scheduler to start tracking sessions</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Insights Tab */}
          <TabsContent value="insights" className="space-y-6">
            {insights ? (
              <div className="grid gap-6 lg:grid-cols-2">
                {/* Performance Overview */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <TrendingUp className="h-5 w-5" />
                      Performance Overview
                    </CardTitle>
                    <CardDescription>
                      Your scheduler performance over the last {insights.period_days} days
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid gap-4 text-center">
                      <div>
                        <div className="text-3xl font-bold text-green-600">
                          {insights.successful_applications}
                        </div>
                        <div className="text-sm text-muted-foreground">
                          Successful Applications
                        </div>
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <div className="text-2xl font-bold">{insights.total_applications}</div>
                          <div className="text-muted-foreground">Total Applied</div>
                        </div>
                        <div>
                          <div className="text-2xl font-bold">{insights.success_rate.toFixed(1)}%</div>
                          <div className="text-muted-foreground">Success Rate</div>
                        </div>
                      </div>
                    </div>
                    
                    <Progress value={insights.success_rate} className="h-2" />
                  </CardContent>
                </Card>

                {/* Top Companies & Platforms */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Building className="h-5 w-5" />
                      Top Targets
                    </CardTitle>
                    <CardDescription>
                      Companies and platforms you've applied to most
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div>
                      <h4 className="font-medium mb-2">Top Companies</h4>
                      <div className="space-y-2">
                        {insights.top_companies.slice(0, 5).map(([company, count]) => (
                          <div key={company} className="flex justify-between text-sm">
                            <span className="truncate">{company}</span>
                            <span className="font-medium">{count}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    
                    <Separator />
                    
                    <div>
                      <h4 className="font-medium mb-2">Top Platforms</h4>
                      <div className="space-y-2">
                        {insights.top_platforms.slice(0, 3).map(([platform, count]) => (
                          <div key={platform} className="flex justify-between text-sm">
                            <span className="capitalize">{platform}</span>
                            <span className="font-medium">{count}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Recommendations */}
                <Card className="lg:col-span-2">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Lightbulb className="h-5 w-5" />
                      Personalized Recommendations
                    </CardTitle>
                    <CardDescription>
                      AI-powered suggestions to improve your job search success
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {insights.recommendations.map((recommendation, index) => (
                        <div key={index} className="flex items-start gap-3 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                          <Award className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" />
                          <p className="text-sm text-blue-800">{recommendation}</p>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            ) : (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center space-y-4">
                    <BarChart3 className="h-12 w-12 text-muted-foreground mx-auto" />
                    <div className="space-y-2">
                      <h3 className="text-lg font-semibold">No Insights Available</h3>
                      <p className="text-muted-foreground">
                        {schedulerStatus?.enabled 
                          ? "Use the scheduler for a few days to generate insights" 
                          : "Enable the scheduler to start generating insights"
                        }
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}; 