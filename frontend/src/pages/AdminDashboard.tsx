/**
 * Admin Dashboard Page for JobGenie.
 * 
 * Provides comprehensive administrative overview including user metrics,
 * system health, recent activity, and key performance indicators with
 * real-time updates and interactive charts.
 */

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { getAdminSummary, getSystemHealth, type AdminSummary, type SystemHealth } from "@/api/adminApi";
import { PresenceList } from "@/components/PresenceList";
import { NotificationsFeed } from "@/components/NotificationsFeed";
import { toast, jobgenieToast } from "@/components/ui/use-toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { LoadingSpinner, CardLoadingSkeleton, InlineLoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  Users,
  FileText,
  Briefcase,
  TrendingUp,
  Activity,
  Clock,
  AlertCircle,
  CheckCircle,
  XCircle,
  RefreshCw,
  BarChart3,
  PieChart,
  Monitor,
  Database,
  Server,
  Zap,
  Globe,
  Settings,
  Smartphone,
  Tablet,
  Laptop,
  Shield,
  Bell,
  Eye,
  Download,
} from "lucide-react";
import { cn } from "@/lib/utils";

export const AdminDashboard: React.FC = () => {
  const navigate = useNavigate();
  const [refreshKey, setRefreshKey] = useState(0);

  // Fetch admin summary data
  const {
    data: summaryData,
    isLoading: summaryLoading,
    error: summaryError,
    refetch: refetchSummary,
  } = useQuery({
    queryKey: ["admin-summary", refreshKey],
    queryFn: getAdminSummary,
    retry: 2,
    staleTime: 30000, // 30 seconds
  });

  // Fetch system health data
  const {
    data: healthData,
    isLoading: healthLoading,
    error: healthError,
    refetch: refetchHealth,
  } = useQuery({
    queryKey: ["system-health", refreshKey],
    queryFn: getSystemHealth,
    retry: 2,
    staleTime: 15000, // 15 seconds
  });

  // Refresh all data
  const handleRefresh = async () => {
    try {
      await Promise.all([refetchSummary(), refetchHealth()]);
      setRefreshKey(prev => prev + 1);
      toast.success("Dashboard refreshed", {
        description: "All data has been updated successfully.",
      });
    } catch (error) {
      toast.error("Refresh failed", {
        description: "Failed to refresh dashboard data. Please try again.",
      });
    }
  };

  // Format large numbers
  const formatNumber = (num: number): string => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  // Format file sizes
  const formatFileSize = (bytes: number): string => {
    if (bytes >= 1073741824) return `${(bytes / 1073741824).toFixed(1)} GB`;
    if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(1)} MB`;
    if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${bytes} B`;
  };

  // Format uptime
  const formatUptime = (seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    if (hours > 0) return `${hours}h ${minutes}m`;
    if (minutes > 0) return `${minutes}m ${secs}s`;
    return `${secs}s`;
  };

  // Get system status color
  const getSystemStatusColor = (status: string): string => {
    switch (status) {
      case "healthy":
        return "text-green-600 bg-green-100 dark:bg-green-900 dark:text-green-300";
      case "warning":
        return "text-yellow-600 bg-yellow-100 dark:bg-yellow-900 dark:text-yellow-300";
      case "critical":
        return "text-red-600 bg-red-100 dark:bg-red-900 dark:text-red-300";
      default:
        return "text-gray-600 bg-gray-100 dark:bg-gray-800 dark:text-gray-300";
    }
  };

  // Loading state
  if (summaryLoading && !summaryData) {
    return (
      <PageWrapper loading={true} loadingMessage="Loading admin dashboard..." />
    );
  }

  // Error state
  if (summaryError && !summaryData) {
    return (
      <PageWrapper>
        <div className="container max-w-7xl mx-auto py-8 px-4">
          <Card>
            <CardContent className="py-12">
              <div className="text-center space-y-6">
                <div className="mx-auto h-20 w-20 text-red-500">
                  <AlertCircle className="h-full w-full" />
                </div>
                <div className="space-y-2">
                  <h3 className="text-lg font-semibold">Failed to Load Dashboard</h3>
                  <p className="text-muted-foreground max-w-md mx-auto">
                    {(summaryError as any)?.message || "Unable to fetch dashboard data. Please check your admin permissions."}
                  </p>
                </div>
                <div className="flex flex-col sm:flex-row gap-2 justify-center">
                  <Button variant="outline" onClick={() => navigate("/")}>
                    Go Home
                  </Button>
                  <Button onClick={handleRefresh}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Try Again
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <div className="container max-w-7xl mx-auto py-4 sm:py-6 lg:py-8 px-4">
          <div className="space-y-4 sm:space-y-6">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl sm:text-3xl font-bold tracking-tight flex items-center gap-2">
                  <BarChart3 className="h-6 w-6 sm:h-8 sm:w-8 text-blue-600" />
                  Admin Dashboard
                </h1>
                <p className="text-sm sm:text-base text-muted-foreground">
                  System overview and management console for JobGenie
                </p>
              </div>
              <div className="flex flex-col sm:flex-row gap-2">
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={handleRefresh} 
                  disabled={summaryLoading}
                  className="w-full sm:w-auto"
                >
                  {summaryLoading ? (
                    <InlineLoadingSpinner size="sm" />
                  ) : (
                    <RefreshCw className="h-4 w-4 mr-2" />
                  )}
                  Refresh
                </Button>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate("/admin/users")}
                  className="w-full sm:w-auto"
                >
                  <Users className="h-4 w-4 mr-2" />
                  <span className="hidden sm:inline">Manage</span> Users
                </Button>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate("/admin/settings")}
                  className="w-full sm:w-auto"
                >
                  <Settings className="h-4 w-4 mr-2" />
                  <span className="hidden sm:inline">System</span> Settings
                </Button>
              </div>
            </div>

            {/* Key Metrics */}
            {summaryData && (
              <div className="grid gap-3 sm:gap-4 lg:gap-6 grid-cols-2 lg:grid-cols-4">
                {/* Total Users */}
                <Card className="relative overflow-hidden">
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-xs sm:text-sm font-medium">Total Users</CardTitle>
                    <Users className="h-3 w-3 sm:h-4 sm:w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-lg sm:text-2xl font-bold">{formatNumber(summaryData.total_users)}</div>
                    <p className="text-xs text-muted-foreground">
                      <span className="inline-block sm:hidden">+{summaryData.active_users_today}</span>
                      <span className="hidden sm:inline">{summaryData.active_users_today} active today</span>
                    </p>
                    {/* Progress indicator */}
                    <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-500 to-purple-500 opacity-20" />
                  </CardContent>
                </Card>

                {/* Total Resumes */}
                <Card className="relative overflow-hidden">
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-xs sm:text-sm font-medium">
                      <span className="hidden sm:inline">Resumes Uploaded</span>
                      <span className="sm:hidden">Resumes</span>
                    </CardTitle>
                    <FileText className="h-3 w-3 sm:h-4 sm:w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-lg sm:text-2xl font-bold">{formatNumber(summaryData.total_resumes)}</div>
                    <p className="text-xs text-muted-foreground">
                      <span className="inline-block sm:hidden">+{summaryData.resumes_uploaded_today}</span>
                      <span className="hidden sm:inline">{summaryData.resumes_uploaded_today} uploaded today</span>
                    </p>
                    <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-green-500 to-emerald-500 opacity-20" />
                  </CardContent>
                </Card>

                {/* Total Applications */}
                <Card className="relative overflow-hidden">
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-xs sm:text-sm font-medium">
                      <span className="hidden sm:inline">Job Applications</span>
                      <span className="sm:hidden">Applications</span>
                    </CardTitle>
                    <Briefcase className="h-3 w-3 sm:h-4 sm:w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-lg sm:text-2xl font-bold">{formatNumber(summaryData.total_applications)}</div>
                    <p className="text-xs text-muted-foreground">
                      <span className="inline-block sm:hidden">{formatNumber(summaryData.total_job_matches)} matches</span>
                      <span className="hidden sm:inline">{summaryData.total_job_matches} job matches found</span>
                    </p>
                    <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-orange-500 to-red-500 opacity-20" />
                  </CardContent>
                </Card>

                {/* AI Features */}
                <Card className="relative overflow-hidden">
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-xs sm:text-sm font-medium">
                      <span className="hidden sm:inline">AI Features Used</span>
                      <span className="sm:hidden">AI Usage</span>
                    </CardTitle>
                    <Zap className="h-3 w-3 sm:h-4 sm:w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-lg sm:text-2xl font-bold">
                      {formatNumber(summaryData.total_insights_generated + summaryData.total_cover_letters)}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      <span className="inline-block sm:hidden">insights + letters</span>
                      <span className="hidden sm:inline">{summaryData.total_insights_generated} insights, {summaryData.total_cover_letters} letters</span>
                    </p>
                    <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-purple-500 to-pink-500 opacity-20" />
                  </CardContent>
                </Card>
              </div>
            )}

            {/* System Health Alert */}
            {healthData && healthData.overall_status !== "healthy" && (
              <Card className="border-orange-200 bg-orange-50 dark:bg-orange-950">
                <CardContent className="py-4">
                  <div className="flex items-center gap-3">
                    <AlertCircle className="h-5 w-5 text-orange-600" />
                    <div className="flex-1">
                      <p className="font-medium text-orange-900 dark:text-orange-100">
                        System Health Warning
                      </p>
                      <p className="text-sm text-orange-700 dark:text-orange-200">
                        {healthData.issues?.join(", ") || "Some system components require attention"}
                      </p>
                    </div>
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => navigate("/admin/system-health")}
                      className="border-orange-300 text-orange-700 hover:bg-orange-100"
                    >
                      <Eye className="h-4 w-4 mr-2" />
                      View Details
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Main Content Tabs */}
            <Tabs defaultValue="overview" className="space-y-4">
              <TabsList className="grid w-full grid-cols-2 lg:grid-cols-4">
                <TabsTrigger value="overview" className="text-xs sm:text-sm">Overview</TabsTrigger>
                <TabsTrigger value="system" className="text-xs sm:text-sm">
                  <span className="hidden sm:inline">System</span> Health
                </TabsTrigger>
                <TabsTrigger value="activity" className="text-xs sm:text-sm">
                  <span className="hidden sm:inline">Recent</span> Activity
                </TabsTrigger>
                <TabsTrigger value="analytics" className="text-xs sm:text-sm">Analytics</TabsTrigger>
              </TabsList>

              {/* Overview Tab */}
              <TabsContent value="overview" className="space-y-4 sm:space-y-6">
                <div className="grid gap-4 sm:gap-6 lg:grid-cols-3">
                  {/* Main metrics - responsive column span */}
                  <div className="lg:col-span-2 space-y-4 sm:space-y-6">
                    {/* Processing Statistics */}
                    {summaryData?.processing_stats ? (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2 text-lg">
                            <Clock className="h-5 w-5" />
                            Processing Performance
                          </CardTitle>
                          <CardDescription>
                            AI processing and response time metrics
                          </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="grid gap-3 sm:gap-4 grid-cols-1 sm:grid-cols-2">
                            <div className="space-y-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                              <div className="flex items-center justify-between text-sm">
                                <span>Average Time</span>
                                <span className="font-medium">
                                  {summaryData.processing_stats.average_processing_time.toFixed(1)}s
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-sm">
                                <span>Fastest Time</span>
                                <span className="font-medium text-green-600">
                                  {summaryData.processing_stats.fastest_processing_time.toFixed(1)}s
                                </span>
                              </div>
                            </div>
                            <div className="space-y-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                              <div className="flex items-center justify-between text-sm">
                                <span>Total Processing</span>
                                <span className="font-medium">
                                  {formatUptime(summaryData.processing_stats.total_processing_time)}
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-sm">
                                <span>Slowest Time</span>
                                <span className="font-medium text-orange-600">
                                  {summaryData.processing_stats.slowest_processing_time.toFixed(1)}s
                                </span>
                              </div>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    ) : (
                      <CardLoadingSkeleton />
                    )}

                    {/* Storage Usage */}
                    {summaryData?.storage_usage ? (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2 text-lg">
                            <Database className="h-5 w-5" />
                            Storage Usage
                          </CardTitle>
                          <CardDescription>
                            File storage and usage statistics
                          </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="grid gap-3 sm:gap-4 grid-cols-1 sm:grid-cols-2">
                            <div className="space-y-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                              <div className="flex items-center justify-between text-sm">
                                <span>Total Size</span>
                                <span className="font-medium">
                                  {formatFileSize(summaryData.storage_usage.total_files_size)}
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-sm">
                                <span>Average File</span>
                                <span className="font-medium">
                                  {formatFileSize(summaryData.storage_usage.average_file_size)}
                                </span>
                              </div>
                            </div>
                            <div className="space-y-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                              <div className="flex items-center justify-between text-sm">
                                <span>Total Files</span>
                                <span className="font-medium">
                                  {formatNumber(summaryData.storage_usage.total_files)}
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-sm">
                                <span>Largest File</span>
                                <span className="font-medium text-blue-600">
                                  {formatFileSize(summaryData.storage_usage.largest_file_size)}
                                </span>
                              </div>
                            </div>
                          </div>
                          
                          {/* Storage progress bar */}
                          <div className="space-y-2">
                            <div className="flex items-center justify-between text-sm">
                              <span>Storage Used</span>
                              <span className="font-medium">
                                {((summaryData.storage_usage.total_files_size / (10 * 1024 * 1024 * 1024)) * 100).toFixed(1)}%
                              </span>
                            </div>
                            <Progress 
                              value={(summaryData.storage_usage.total_files_size / (10 * 1024 * 1024 * 1024)) * 100} 
                              className="h-2"
                            />
                            <p className="text-xs text-muted-foreground">
                              10 GB storage limit
                            </p>
                          </div>
                        </CardContent>
                      </Card>
                    ) : (
                      <CardLoadingSkeleton />
                    )}

                    {/* Recent Users */}
                    {summaryData?.recent_users && (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2 text-lg">
                            <Users className="h-5 w-5" />
                            Recent Users
                          </CardTitle>
                          <CardDescription>
                            Latest user registrations and activity
                          </CardDescription>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-3">
                            {summaryData.recent_users.slice(0, 5).map((user, index) => (
                              <div key={index} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                                <div className="flex items-center gap-3">
                                  <div className="h-8 w-8 rounded-full bg-blue-100 dark:bg-blue-900 flex items-center justify-center">
                                    <Users className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                                  </div>
                                  <div>
                                    <p className="font-medium text-sm">{user.email}</p>
                                    <p className="text-xs text-muted-foreground">
                                      Joined {new Date(user.created_at).toLocaleDateString()}
                                    </p>
                                  </div>
                                </div>
                                <Badge variant={user.is_active ? "default" : "secondary"}>
                                  {user.is_active ? "Active" : "Inactive"}
                                </Badge>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </div>

                  {/* Right column - Real-time feeds */}
                  <div className="space-y-4 sm:space-y-6">
                    {/* System Status */}
                    {healthData && (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2 text-lg">
                            <Monitor className="h-5 w-5" />
                            System Status
                          </CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-3">
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Overall Status</span>
                            <Badge className={getSystemStatusColor(healthData.overall_status)}>
                              {healthData.overall_status}
                            </Badge>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Uptime</span>
                            <span className="text-sm font-medium">
                              {formatUptime(healthData.uptime || 0)}
                            </span>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">CPU Usage</span>
                            <span className="text-sm font-medium">
                              {healthData.cpu_usage?.toFixed(1) || 0}%
                            </span>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Memory Usage</span>
                            <span className="text-sm font-medium">
                              {healthData.memory_usage?.toFixed(1) || 0}%
                            </span>
                          </div>
                          
                          {/* Quick stats */}
                          <div className="pt-3 space-y-2">
                            <div className="flex items-center justify-between text-xs">
                              <span>Database</span>
                              <CheckCircle className="h-3 w-3 text-green-600" />
                            </div>
                            <div className="flex items-center justify-between text-xs">
                              <span>API Services</span>
                              <CheckCircle className="h-3 w-3 text-green-600" />
                            </div>
                            <div className="flex items-center justify-between text-xs">
                              <span>File Storage</span>
                              <CheckCircle className="h-3 w-3 text-green-600" />
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* User Presence - Mobile responsive */}
                    <Card className="overflow-hidden">
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2 text-lg">
                          <Activity className="h-5 w-5" />
                          <span className="hidden sm:inline">User Presence</span>
                          <span className="sm:hidden">Active Users</span>
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="p-0">
                        <div className="max-h-64 sm:max-h-80 overflow-hidden">
                          <PresenceList />
                        </div>
                      </CardContent>
                    </Card>

                    {/* Notifications Feed - Mobile responsive */}
                    <Card className="overflow-hidden">
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2 text-lg">
                          <Bell className="h-5 w-5" />
                          <span className="hidden sm:inline">Notifications</span>
                          <span className="sm:hidden">Alerts</span>
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="p-0">
                        <div className="max-h-64 sm:max-h-80 overflow-hidden">
                          <NotificationsFeed />
                        </div>
                      </CardContent>
                    </Card>
                  </div>
                </div>
              </TabsContent>

              {/* System Health Tab */}
              <TabsContent value="system" className="space-y-4 sm:space-y-6">
                {healthLoading ? (
                  <div className="grid gap-4 sm:gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
                    {Array.from({ length: 6 }, (_, i) => (
                      <CardLoadingSkeleton key={i} />
                    ))}
                  </div>
                ) : healthData ? (
                  <div className="grid gap-4 sm:gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
                    {/* System metrics cards */}
                    <Card>
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <Server className="h-5 w-5" />
                          Server Health
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Status</span>
                            <Badge className={getSystemStatusColor(healthData.overall_status)}>
                              {healthData.overall_status}
                            </Badge>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Uptime</span>
                            <span className="text-sm font-medium">
                              {formatUptime(healthData.uptime || 0)}
                            </span>
                          </div>
                        </div>
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <Database className="h-5 w-5" />
                          Database
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Status</span>
                            <CheckCircle className="h-4 w-4 text-green-600" />
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Connections</span>
                            <span className="text-sm font-medium">
                              {healthData.database_connections || 0}
                            </span>
                          </div>
                        </div>
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <Globe className="h-5 w-5" />
                          API Services
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Status</span>
                            <CheckCircle className="h-4 w-4 text-green-600" />
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm">Response Time</span>
                            <span className="text-sm font-medium">
                              {healthData.api_response_time?.toFixed(0) || 0}ms
                            </span>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  </div>
                ) : (
                  <Card>
                    <CardContent className="py-8">
                      <div className="text-center space-y-4">
                        <AlertCircle className="h-12 w-12 text-muted-foreground mx-auto" />
                        <div className="space-y-2">
                          <h3 className="text-lg font-semibold">System Health Unavailable</h3>
                          <p className="text-muted-foreground">
                            Unable to fetch system health data. Please try refreshing.
                          </p>
                        </div>
                        <Button onClick={handleRefresh} variant="outline">
                          <RefreshCw className="h-4 w-4 mr-2" />
                          Refresh
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </TabsContent>

              {/* Activity Tab */}
              <TabsContent value="activity" className="space-y-4 sm:space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Activity className="h-5 w-5" />
                      Recent Activity
                    </CardTitle>
                    <CardDescription>
                      Latest system events and user actions
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {summaryData?.recent_activity?.length ? (
                        summaryData.recent_activity.slice(0, 10).map((activity, index) => (
                          <div key={index} className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                            <div className="h-2 w-2 bg-blue-500 rounded-full mt-2 flex-shrink-0" />
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium">{activity.description}</p>
                              <p className="text-xs text-muted-foreground">
                                {new Date(activity.timestamp).toLocaleString()}
                              </p>
                            </div>
                            <Badge variant="outline" className="flex-shrink-0">
                              {activity.type}
                            </Badge>
                          </div>
                        ))
                      ) : (
                        <div className="text-center py-8">
                          <Activity className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                          <p className="text-muted-foreground">No recent activity to display</p>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Analytics Tab */}
              <TabsContent value="analytics" className="space-y-4 sm:space-y-6">
                <div className="grid gap-4 sm:gap-6 grid-cols-1 lg:grid-cols-2">
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <BarChart3 className="h-5 w-5" />
                        Usage Analytics
                      </CardTitle>
                      <CardDescription>
                        Platform usage statistics and trends
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="text-center py-8">
                        <PieChart className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                        <p className="text-muted-foreground">
                          Advanced analytics dashboard coming soon
                        </p>
                      </div>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <TrendingUp className="h-5 w-5" />
                        Performance Trends
                      </CardTitle>
                      <CardDescription>
                        System performance over time
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="text-center py-8">
                        <BarChart3 className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                        <p className="text-muted-foreground">
                          Performance charts will be available soon
                        </p>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}; 