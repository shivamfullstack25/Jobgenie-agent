/**
 * Scheduler Controls Page for JobGenie Frontend.
 * 
 * Comprehensive interface for managing the autonomous job search scheduler
 * with start/pause/resume controls, status monitoring, session history,
 * manual triggers, and analytics dashboard.
 */

import React, { useState, useEffect, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Play, 
  Pause, 
  Square, 
  RefreshCw, 
  Clock, 
  CheckCircle2, 
  XCircle, 
  AlertCircle,
  Zap,
  BarChart3,
  Calendar,
  Activity,
  Settings,
  Bot,
  Target,
  TrendingUp,
  Users,
  Loader2,
  PlayCircle,
  PauseCircle,
  StopCircle,
  Timer,
  Building
} from "lucide-react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  SchedulerStatus,
  SchedulerControlResponse,
  SchedulerSession,
  SchedulerSessionsResponse,
  ManualRunResponse,
  startScheduler,
  pauseScheduler,
  resumeScheduler,
  getSchedulerStatus,
  runSchedulerNow,
  getSchedulerSessions,
  getSchedulerStatusColor,
  getSchedulerStatusDisplayName,
  getSessionStatusColor,
  formatDuration,
  formatNextRun,
  calculateSuccessRate,
  validateMaxApplications,
  canStartScheduler,
  canPauseScheduler,
  canResumeScheduler,
  canRunManually
} from "@/api/schedulerControlApi";

export const SchedulerControls: React.FC = () => {
  // State management
  const [status, setStatus] = useState<SchedulerStatus | null>(null);
  const [sessions, setSessions] = useState<SchedulerSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [showManualRun, setShowManualRun] = useState(false);
  const [maxApplications, setMaxApplications] = useState(25);
  const [activeTab, setActiveTab] = useState<"overview" | "sessions" | "settings">("overview");

  // Session pagination
  const [sessionPage, setSessionPage] = useState(0);
  const [sessionPageSize] = useState(10);
  const [totalSessions, setTotalSessions] = useState(0);
  const [hasMoreSessions, setHasMoreSessions] = useState(false);

  // Fetch scheduler status
  const fetchStatus = useCallback(async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      else setRefreshing(true);
      
      const statusData = await getSchedulerStatus();
      setStatus(statusData);
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to fetch scheduler status",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Fetch scheduler sessions
  const fetchSessions = useCallback(async (page = 0, append = false) => {
    try {
      const sessionsData = await getSchedulerSessions(
        sessionPageSize,
        page * sessionPageSize
      );
      
      if (append) {
        setSessions(prev => [...prev, ...sessionsData.sessions]);
      } else {
        setSessions(sessionsData.sessions);
      }
      
      setTotalSessions(sessionsData.total_count);
      setHasMoreSessions(sessionsData.has_more);
      setSessionPage(page);
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to fetch scheduler sessions",
        variant: "destructive"
      });
    }
  }, [sessionPageSize]);

  // Initial data fetch
  useEffect(() => {
    fetchStatus();
    fetchSessions();
  }, [fetchStatus, fetchSessions]);

  // Auto-refresh status every 30 seconds when active
  useEffect(() => {
    if (!status?.active) return;

    const interval = setInterval(() => {
      fetchStatus(false);
    }, 30000);

    return () => clearInterval(interval);
  }, [status?.active, fetchStatus]);

  // Handle scheduler actions
  const handleAction = async (action: () => Promise<SchedulerControlResponse>, actionType: string) => {
    try {
      setActionLoading(actionType);
      
      const response = await action();
      
      toast({
        title: "Success",
        description: response.message,
      });
      
      // Refresh status after action
      await fetchStatus(false);
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || `Failed to ${actionType} scheduler`,
        variant: "destructive"
      });
    } finally {
      setActionLoading(null);
    }
  };

  const handleStart = () => handleAction(startScheduler, "start");
  const handlePause = () => handleAction(pauseScheduler, "pause");
  const handleResume = () => handleAction(resumeScheduler, "resume");

  // Handle manual run
  const handleManualRun = async () => {
    if (!status) return;

    const validation = validateMaxApplications(maxApplications);
    if (!validation.valid) {
      toast({
        title: "Invalid Input",
        description: validation.error,
        variant: "destructive"
      });
      return;
    }

    try {
      setActionLoading("manual");
      
      const response = await runSchedulerNow(maxApplications);
      
      toast({
        title: "Manual Run Started",
        description: `Job search started with up to ${maxApplications} applications`,
      });
      
      setShowManualRun(false);
      
      // Refresh sessions to show new session
      await fetchSessions();
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to start manual job search",
        variant: "destructive"
      });
    } finally {
      setActionLoading(null);
    }
  };

  // Get status badge
  const getStatusBadge = (schedulerStatus: SchedulerStatus) => {
    const statusConfig = {
      active: { 
        label: "Active", 
        color: "bg-green-100 text-green-800 border-green-200",
        icon: PlayCircle 
      },
      paused: { 
        label: "Paused", 
        color: "bg-yellow-100 text-yellow-800 border-yellow-200",
        icon: PauseCircle 
      },
      disabled: { 
        label: "Disabled", 
        color: "bg-gray-100 text-gray-800 border-gray-200",
        icon: StopCircle 
      },
      error: { 
        label: "Error", 
        color: "bg-red-100 text-red-800 border-red-200",
        icon: XCircle 
      },
      maintenance: { 
        label: "Maintenance", 
        color: "bg-purple-100 text-purple-800 border-purple-200",
        icon: Settings 
      },
    };
    
    const config = statusConfig[schedulerStatus.status as keyof typeof statusConfig];
    const Icon = config?.icon || AlertCircle;
    
    return (
      <Badge variant="outline" className={config?.color || "bg-gray-100 text-gray-800 border-gray-200"}>
        <Icon className="h-3 w-3 mr-1" />
        {config?.label || schedulerStatus.status}
      </Badge>
    );
  };

  // Get session status badge
  const getSessionStatusBadge = (session: SchedulerSession) => {
    const statusConfig = {
      pending: { 
        label: "Pending", 
        color: "bg-yellow-100 text-yellow-800 border-yellow-200",
        icon: Clock 
      },
      running: { 
        label: "Running", 
        color: "bg-blue-100 text-blue-800 border-blue-200",
        icon: Loader2 
      },
      completed: { 
        label: "Completed", 
        color: "bg-green-100 text-green-800 border-green-200",
        icon: CheckCircle2 
      },
      failed: { 
        label: "Failed", 
        color: "bg-red-100 text-red-800 border-red-200",
        icon: XCircle 
      },
      cancelled: { 
        label: "Cancelled", 
        color: "bg-gray-100 text-gray-800 border-gray-200",
        icon: Square 
      },
    };
    
    const config = statusConfig[session.status as keyof typeof statusConfig];
    const Icon = config?.icon || AlertCircle;
    
    return (
      <Badge variant="outline" className={config?.color || "bg-gray-100 text-gray-800 border-gray-200"}>
        {session.status === "running" ? (
          <Loader2 className="h-3 w-3 mr-1 animate-spin" />
        ) : (
          <Icon className="h-3 w-3 mr-1" />
        )}
        {config?.label || session.status}
      </Badge>
    );
  };

  if (loading) {
    return (
      <PageWrapper>
        <div className="flex items-center justify-center min-h-[400px]">
          <LoadingSpinner size="lg" />
        </div>
      </PageWrapper>
    );
  }

  if (!status) {
    return (
      <PageWrapper>
        <div className="container mx-auto px-4 py-8">
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Failed to load scheduler status. Please refresh the page and try again.
            </AlertDescription>
          </Alert>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper>
      <div className="container mx-auto px-4 py-8 space-y-8">
        {/* Header */}
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
              <Bot className="h-8 w-8 text-primary" />
              Scheduler Controls
            </h1>
            <p className="text-muted-foreground">
              Manage your autonomous job search assistant
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => fetchStatus(false)}
              disabled={refreshing}
            >
              <RefreshCw className={cn("mr-2 h-4 w-4", refreshing && "animate-spin")} />
              Refresh
            </Button>
          </div>
        </div>

        {/* Status Overview Card */}
        <Card className="border-l-4 border-l-primary">
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Activity className="h-5 w-5" />
                Scheduler Status
              </span>
              {getStatusBadge(status)}
            </CardTitle>
            <CardDescription>{status.message}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Status Info */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="flex items-center gap-3">
                <div className={cn(
                  "w-3 h-3 rounded-full",
                  status.active ? "bg-green-500 animate-pulse" : "bg-gray-400"
                )} />
                <div>
                  <p className="text-sm font-medium">Status</p>
                  <p className="text-lg font-bold">
                    {getSchedulerStatusDisplayName(status.status)}
                  </p>
                </div>
              </div>
              
              {status.next_run_at && (
                <div className="flex items-center gap-3">
                  <Calendar className="h-5 w-5 text-muted-foreground" />
                  <div>
                    <p className="text-sm font-medium">Next Run</p>
                    <p className="text-lg font-bold">
                      {formatNextRun(status.next_run_at)}
                    </p>
                  </div>
                </div>
              )}
              
              <div className="flex items-center gap-3">
                <Timer className="h-5 w-5 text-muted-foreground" />
                <div>
                  <p className="text-sm font-medium">Schedule</p>
                  <p className="text-lg font-bold">
                    {status.active ? "Daily" : "Inactive"}
                  </p>
                </div>
              </div>
            </div>

            {/* Control Buttons */}
            <div className="flex flex-wrap gap-3">
              {!status.active && canStartScheduler(status) && (
                <Button 
                  onClick={handleStart}
                  disabled={actionLoading === "start"}
                  className="flex-1 min-w-[140px]"
                >
                  {actionLoading === "start" ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Starting...
                    </>
                  ) : (
                    <>
                      <Play className="mr-2 h-4 w-4" />
                      Start Scheduler
                    </>
                  )}
                </Button>
              )}
              
              {status.active && canPauseScheduler(status) && (
                <Button 
                  variant="outline"
                  onClick={handlePause}
                  disabled={actionLoading === "pause"}
                  className="flex-1 min-w-[140px]"
                >
                  {actionLoading === "pause" ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Pausing...
                    </>
                  ) : (
                    <>
                      <Pause className="mr-2 h-4 w-4" />
                      Pause Scheduler
                    </>
                  )}
                </Button>
              )}
              
              {!status.active && canResumeScheduler(status) && (
                <Button 
                  onClick={handleResume}
                  disabled={actionLoading === "resume"}
                  className="flex-1 min-w-[140px]"
                >
                  {actionLoading === "resume" ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Resuming...
                    </>
                  ) : (
                    <>
                      <Play className="mr-2 h-4 w-4" />
                      Resume Scheduler
                    </>
                  )}
                </Button>
              )}
              
              {canRunManually(status) && (
                <Dialog open={showManualRun} onOpenChange={setShowManualRun}>
                  <DialogTrigger asChild>
                    <Button variant="secondary" className="flex-1 min-w-[140px]">
                      <Zap className="mr-2 h-4 w-4" />
                      Run Now
                    </Button>
                  </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle>Manual Job Search</DialogTitle>
                      <DialogDescription>
                        Trigger an immediate job search and application process
                      </DialogDescription>
                    </DialogHeader>
                    
                    <div className="space-y-4">
                      <div>
                        <Label htmlFor="maxApps">Maximum Applications</Label>
                        <Input
                          id="maxApps"
                          type="number"
                          min="1"
                          max="50"
                          value={maxApplications}
                          onChange={(e) => setMaxApplications(parseInt(e.target.value) || 25)}
                          className="mt-1"
                        />
                        <p className="text-xs text-muted-foreground mt-1">
                          Number of job applications to submit (1-50)
                        </p>
                      </div>
                    </div>
                    
                    <DialogFooter>
                      <Button variant="outline" onClick={() => setShowManualRun(false)}>
                        Cancel
                      </Button>
                      <Button 
                        onClick={handleManualRun}
                        disabled={actionLoading === "manual"}
                      >
                        {actionLoading === "manual" ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Starting...
                          </>
                        ) : (
                          <>
                            <Zap className="mr-2 h-4 w-4" />
                            Start Search
                          </>
                        )}
                      </Button>
                    </DialogFooter>
                  </DialogContent>
                </Dialog>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Tabs Section */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="sessions">Session History</TabsTrigger>
            <TabsTrigger value="settings">Settings</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center gap-2">
                    <Target className="h-5 w-5 text-blue-500" />
                    <div>
                      <p className="text-sm font-medium">Total Sessions</p>
                      <p className="text-2xl font-bold">{totalSessions}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-5 w-5 text-green-500" />
                    <div>
                      <p className="text-sm font-medium">Completed</p>
                      <p className="text-2xl font-bold">
                        {sessions.filter(s => s.status === "completed").length}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center gap-2">
                    <TrendingUp className="h-5 w-5 text-purple-500" />
                    <div>
                      <p className="text-sm font-medium">Success Rate</p>
                      <p className="text-2xl font-bold">
                        {sessions.length > 0 
                          ? calculateSuccessRate(
                              sessions.filter(s => s.status === "completed").length,
                              sessions.filter(s => s.status !== "pending" && s.status !== "running").length
                            )
                          : "0%"
                        }
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Recent Sessions */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5" />
                  Recent Sessions
                </CardTitle>
                <CardDescription>
                  Latest job search and application sessions
                </CardDescription>
              </CardHeader>
              <CardContent>
                {sessions.length === 0 ? (
                  <div className="text-center py-8">
                    <Clock className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                    <h3 className="text-lg font-semibold mb-2">No sessions yet</h3>
                    <p className="text-muted-foreground">
                      Start the scheduler or run a manual search to see sessions here
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {sessions.slice(0, 5).map((session) => (
                      <div key={session.id} className="flex items-center justify-between p-4 border rounded-lg">
                        <div className="flex items-center gap-3">
                          <div>
                            <div className="flex items-center gap-2 mb-1">
                              <h4 className="font-medium">
                                {session.session_type === "manual" ? "Manual Search" : "Scheduled Search"}
                              </h4>
                              {getSessionStatusBadge(session)}
                            </div>
                            <p className="text-sm text-muted-foreground">
                              {new Date(session.started_at).toLocaleDateString()} at{" "}
                              {new Date(session.started_at).toLocaleTimeString()}
                            </p>
                          </div>
                        </div>
                        
                        <div className="text-right">
                          <p className="text-sm font-medium">
                            {session.job_results.successful} / {session.job_results.attempted} applications
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {session.duration_seconds ? formatDuration(session.duration_seconds) : "Running..."}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Sessions Tab */}
          <TabsContent value="sessions" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Session History</CardTitle>
                <CardDescription>
                  Complete history of job search sessions with detailed results
                </CardDescription>
              </CardHeader>
              <CardContent>
                {sessions.length === 0 ? (
                  <div className="text-center py-8">
                    <Clock className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                    <h3 className="text-lg font-semibold mb-2">No sessions found</h3>
                    <p className="text-muted-foreground">
                      Start the scheduler or run a manual search to see session history
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {sessions.map((session) => (
                      <Card key={session.id} className="border-l-4 border-l-blue-500">
                        <CardContent className="p-6">
                          <div className="flex items-center justify-between mb-4">
                            <div className="flex items-center gap-3">
                              <div>
                                <h3 className="font-semibold flex items-center gap-2">
                                  {session.session_type === "manual" ? "Manual Search" : "Scheduled Search"}
                                  {getSessionStatusBadge(session)}
                                </h3>
                                <p className="text-sm text-muted-foreground">
                                  Started: {new Date(session.started_at).toLocaleString()}
                                </p>
                                {session.completed_at && (
                                  <p className="text-sm text-muted-foreground">
                                    Duration: {formatDuration(session.duration_seconds)}
                                  </p>
                                )}
                              </div>
                            </div>
                          </div>
                          
                          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                            <div className="text-center">
                              <p className="text-2xl font-bold text-blue-600">
                                {session.job_results.total_found}
                              </p>
                              <p className="text-xs text-muted-foreground">Jobs Found</p>
                            </div>
                            <div className="text-center">
                              <p className="text-2xl font-bold text-green-600">
                                {session.job_results.successful}
                              </p>
                              <p className="text-xs text-muted-foreground">Applied</p>
                            </div>
                            <div className="text-center">
                              <p className="text-2xl font-bold text-red-600">
                                {session.job_results.failed}
                              </p>
                              <p className="text-xs text-muted-foreground">Failed</p>
                            </div>
                            <div className="text-center">
                              <p className="text-2xl font-bold text-purple-600">
                                {session.job_results.success_rate.toFixed(0)}%
                              </p>
                              <p className="text-xs text-muted-foreground">Success Rate</p>
                            </div>
                          </div>
                          
                          {session.error_info.error_message && (
                            <Alert variant="destructive" className="mt-4">
                              <AlertCircle className="h-4 w-4" />
                              <AlertDescription>
                                {session.error_info.error_message}
                              </AlertDescription>
                            </Alert>
                          )}
                        </CardContent>
                      </Card>
                    ))}
                    
                    {hasMoreSessions && (
                      <div className="text-center">
                        <Button 
                          variant="outline" 
                          onClick={() => fetchSessions(sessionPage + 1, true)}
                        >
                          Load More Sessions
                        </Button>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Settings Tab */}
          <TabsContent value="settings" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Scheduler Settings</CardTitle>
                <CardDescription>
                  Configure your autonomous job search preferences
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-center py-8">
                  <Settings className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                  <h3 className="text-lg font-semibold mb-2">Settings Coming Soon</h3>
                  <p className="text-muted-foreground">
                    Advanced scheduler configuration will be available in the next update
                  </p>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </PageWrapper>
  );
};

export default SchedulerControls; 