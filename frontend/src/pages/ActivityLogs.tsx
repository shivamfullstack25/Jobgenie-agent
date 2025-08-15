/**
 * Activity Logs Page for JobGenie Frontend.
 * 
 * Comprehensive interface for viewing user activity timeline with:
 * - Chronological activity feed with beautiful timeline design
 * - Advanced filtering by type, priority, date range, and search
 * - Activity statistics and analytics dashboard
 * - Responsive design with mobile-optimized layout
 * - Real-time activity updates and notifications
 */

import React, { useState, useEffect, useCallback, useMemo } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Calendar,
  Clock,
  Search,
  Filter,
  TrendingUp,
  Activity,
  BarChart3,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  Download,
  Trash2,
  Eye,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Timer,
  Target,
  Zap,
  Bot,
  FileText,
  Upload,
  User,
  Settings,
  LogOut,
  PieChart,
  Timeline,
  Loader2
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
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  ActivityLog,
  ActivityLogFilters,
  ActivityLogListResponse,
  ActivityLogStats,
  ActivityType,
  fetchActivityLogs,
  getActivityStats,
  getActivityTypes,
  deleteActivityLog,
  getActivityTypeInfo,
  getPriorityInfo,
  formatActivityTime,
  formatDuration,
  groupActivitiesByDate
} from "@/api/activityLogsApi";

export const ActivityLogs: React.FC = () => {
  // State management
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [stats, setStats] = useState<ActivityLogStats | null>(null);
  const [activityTypes, setActivityTypes] = useState<ActivityType[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);

  // Pagination and filtering
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  
  // Filters and search
  const [filters, setFilters] = useState<ActivityLogFilters>({
    sort_by: "timestamp",
    sort_order: "desc"
  });
  const [searchTerm, setSearchTerm] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [selectedLog, setSelectedLog] = useState<ActivityLog | null>(null);
  
  // UI state
  const [activeTab, setActiveTab] = useState<"timeline" | "analytics">("timeline");
  const [viewMode, setViewMode] = useState<"feed" | "grouped">("feed");
  const [statsDateRange, setStatsDateRange] = useState(30);

  // Fetch activity logs with current filters
  const fetchLogs = useCallback(async (page = 1, append = false, showLoading = true) => {
    try {
      if (showLoading && !append) setLoading(true);
      if (append) setLoadingMore(true);
      else setRefreshing(true);
      
      const searchFilters = {
        ...filters,
        search: searchTerm || undefined
      };
      
      const data = await fetchActivityLogs(page, pageSize, searchFilters);
      
      if (append) {
        setLogs(prev => [...prev, ...data.logs]);
      } else {
        setLogs(data.logs);
      }
      
      setTotalCount(data.total_count);
      setHasMore(data.has_more);
      setCurrentPage(page);
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to fetch activity logs",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
      setRefreshing(false);
      setLoadingMore(false);
    }
  }, [filters, searchTerm, pageSize]);

  // Fetch activity statistics
  const fetchStats = useCallback(async () => {
    try {
      const statsData = await getActivityStats(statsDateRange);
      setStats(statsData);
    } catch (error: any) {
      toast({
        title: "Error", 
        description: error.message || "Failed to fetch activity statistics",
        variant: "destructive"
      });
    }
  }, [statsDateRange]);

  // Fetch activity types
  const fetchActivityTypes = useCallback(async () => {
    try {
      const typesData = await getActivityTypes();
      setActivityTypes(typesData.activity_types);
      setCategories(typesData.categories);
    } catch (error: any) {
      console.error("Failed to fetch activity types:", error);
    }
  }, []);

  // Initial data loading
  useEffect(() => {
    fetchLogs();
    fetchStats();
    fetchActivityTypes();
  }, [fetchLogs, fetchStats, fetchActivityTypes]);

  // Handle filter changes
  const handleFilterChange = (key: keyof ActivityLogFilters, value: any) => {
    setFilters(prev => ({
      ...prev,
      [key]: value
    }));
    setCurrentPage(1);
  };

  // Handle search
  const handleSearch = (value: string) => {
    setSearchTerm(value);
    setCurrentPage(1);
  };

  // Load more logs
  const loadMore = () => {
    fetchLogs(currentPage + 1, true, false);
  };

  // Handle log deletion
  const handleDeleteLog = async (logId: string) => {
    try {
      await deleteActivityLog(logId);
      setLogs(prev => prev.filter(log => log.id !== logId));
      toast({
        title: "Success",
        description: "Activity log deleted successfully"
      });
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to delete activity log",
        variant: "destructive"
      });
    }
  };

  // Group logs by date for grouped view
  const groupedLogs = useMemo(() => {
    return groupActivitiesByDate(logs);
  }, [logs]);

  // Get activity icon
  const getActivityIcon = (activityType: string) => {
    const iconMap: Record<string, React.ReactNode> = {
      "UPLOAD": <Upload className="h-4 w-4" />,
      "RESUME_UPDATE": <FileText className="h-4 w-4" />,
      "RESUME_DELETE": <Trash2 className="h-4 w-4" />,
      "JOB_SEARCH": <Search className="h-4 w-4" />,
      "JOB_APPLY": <Target className="h-4 w-4" />,
      "APPLICATION_SUCCESS": <CheckCircle2 className="h-4 w-4" />,
      "APPLICATION_FAILED": <XCircle className="h-4 w-4" />,
      "SCHEDULER_START": <Bot className="h-4 w-4" />,
      "SCHEDULER_PAUSE": <Timer className="h-4 w-4" />,
      "SCHEDULER_RUN": <Zap className="h-4 w-4" />,
      "LOGIN": <User className="h-4 w-4" />,
      "LOGOUT": <LogOut className="h-4 w-4" />,
      "PROFILE_UPDATE": <Settings className="h-4 w-4" />,
      "EXPORT": <Download className="h-4 w-4" />
    };
    
    return iconMap[activityType] || <Activity className="h-4 w-4" />;
  };

  // Render activity log item
  const renderLogItem = (log: ActivityLog, index: number) => {
    const typeInfo = getActivityTypeInfo(log.activity_type);
    const priorityInfo = getPriorityInfo(log.priority);
    
    return (
      <div
        key={log.id}
        className={cn(
          "group relative flex gap-4 pb-6",
          index !== logs.length - 1 && "border-l border-gray-200 ml-6"
        )}
      >
        {/* Timeline dot */}
        <div
          className="relative flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 bg-white"
          style={{ borderColor: typeInfo.color }}
        >
          {getActivityIcon(log.activity_type)}
          {index !== logs.length - 1 && (
            <div className="absolute top-8 left-1/2 h-6 w-px bg-gray-200 -translate-x-1/2" />
          )}
        </div>
        
        {/* Content */}
        <div className="flex-1 min-w-0">
          <Card className="border-l-4 hover:shadow-md transition-shadow" style={{ borderLeftColor: typeInfo.color }}>
            <CardContent className="p-4">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  {/* Header */}
                  <div className="flex items-center gap-2 mb-2">
                    <h3 className="font-semibold text-sm truncate">{log.title}</h3>
                    <Badge 
                      variant="outline" 
                      className="text-xs"
                      style={{ 
                        color: priorityInfo.color,
                        backgroundColor: priorityInfo.bgColor
                      }}
                    >
                      {priorityInfo.label}
                    </Badge>
                    {log.category && (
                      <Badge variant="secondary" className="text-xs">
                        {log.category}
                      </Badge>
                    )}
                  </div>
                  
                  {/* Description */}
                  <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
                    {log.description}
                  </p>
                  
                  {/* Metadata */}
                  <div className="flex items-center gap-4 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {formatActivityTime(log.timestamp)}
                    </div>
                    
                    {log.duration_ms && (
                      <div className="flex items-center gap-1">
                        <Timer className="h-3 w-3" />
                        {formatDuration(log.duration_ms)}
                      </div>
                    )}
                    
                    <div className="flex items-center gap-1">
                      {log.success ? (
                        <>
                          <CheckCircle2 className="h-3 w-3 text-green-500" />
                          <span>Success</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="h-3 w-3 text-red-500" />
                          <span>Failed</span>
                        </>
                      )}
                    </div>
                  </div>
                  
                  {/* Tags */}
                  {log.tags.length > 0 && (
                    <div className="flex gap-1 mt-2 flex-wrap">
                      {log.tags.slice(0, 3).map(tag => (
                        <Badge key={tag} variant="outline" className="text-xs">
                          {tag}
                        </Badge>
                      ))}
                      {log.tags.length > 3 && (
                        <Badge variant="outline" className="text-xs">
                          +{log.tags.length - 3} more
                        </Badge>
                      )}
                    </div>
                  )}
                  
                  {/* Error message */}
                  {log.error_message && (
                    <Alert variant="destructive" className="mt-3">
                      <AlertCircle className="h-4 w-4" />
                      <AlertDescription className="text-sm">
                        {log.error_message}
                      </AlertDescription>
                    </Alert>
                  )}
                </div>
                
                {/* Actions */}
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setSelectedLog(log)}
                  >
                    <Eye className="h-3 w-3" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDeleteLog(log.id)}
                  >
                    <Trash2 className="h-3 w-3" />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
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

  return (
    <PageWrapper>
      <div className="container mx-auto px-4 py-8 space-y-8">
        {/* Header */}
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
              <Timeline className="h-8 w-8 text-primary" />
              Activity Logs
            </h1>
            <p className="text-muted-foreground">
              Track your complete job search journey and activities
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => fetchLogs(1, false, false)}
              disabled={refreshing}
            >
              <RefreshCw className={cn("mr-2 h-4 w-4", refreshing && "animate-spin")} />
              Refresh
            </Button>
          </div>
        </div>

        {/* Search and Filters */}
        <Card>
          <CardContent className="p-6">
            <div className="space-y-4">
              {/* Search */}
              <div className="flex gap-4">
                <div className="flex-1">
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                    <Input
                      placeholder="Search activities..."
                      value={searchTerm}
                      onChange={(e) => handleSearch(e.target.value)}
                      className="pl-10"
                    />
                  </div>
                </div>
                <Button
                  variant="outline"
                  onClick={() => setShowFilters(!showFilters)}
                >
                  <Filter className="mr-2 h-4 w-4" />
                  Filters
                  {showFilters ? <ChevronUp className="ml-2 h-4 w-4" /> : <ChevronDown className="ml-2 h-4 w-4" />}
                </Button>
              </div>

              {/* Advanced Filters */}
              {showFilters && (
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-4 border-t">
                  <div>
                    <Label htmlFor="activityType">Activity Type</Label>
                    <Select
                      value={filters.activity_type || ""}
                      onValueChange={(value) => handleFilterChange("activity_type", value || undefined)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="All types" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="">All types</SelectItem>
                        {activityTypes.map(type => (
                          <SelectItem key={type.value} value={type.value}>
                            {type.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div>
                    <Label htmlFor="priority">Priority</Label>
                    <Select
                      value={filters.priority || ""}
                      onValueChange={(value) => handleFilterChange("priority", value || undefined)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="All priorities" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="">All priorities</SelectItem>
                        <SelectItem value="LOW">Low</SelectItem>
                        <SelectItem value="MEDIUM">Medium</SelectItem>
                        <SelectItem value="HIGH">High</SelectItem>
                        <SelectItem value="CRITICAL">Critical</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div>
                    <Label htmlFor="category">Category</Label>
                    <Select
                      value={filters.category || ""}
                      onValueChange={(value) => handleFilterChange("category", value || undefined)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="All categories" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="">All categories</SelectItem>
                        {categories.map(category => (
                          <SelectItem key={category} value={category}>
                            {category}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div>
                    <Label htmlFor="success">Status</Label>
                    <Select
                      value={filters.success !== undefined ? filters.success.toString() : ""}
                      onValueChange={(value) => 
                        handleFilterChange("success", value === "" ? undefined : value === "true")
                      }
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="All statuses" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="">All statuses</SelectItem>
                        <SelectItem value="true">Success</SelectItem>
                        <SelectItem value="false">Failed</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="timeline">Activity Timeline</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
          </TabsList>

          {/* Timeline Tab */}
          <TabsContent value="timeline" className="space-y-6">
            {logs.length === 0 ? (
              <Card>
                <CardContent className="p-12 text-center">
                  <Activity className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                  <h3 className="text-lg font-semibold mb-2">No activities found</h3>
                  <p className="text-muted-foreground">
                    {searchTerm || Object.values(filters).some(v => v)
                      ? "Try adjusting your search or filters"
                      : "Start using JobGenie to see your activity timeline here"
                    }
                  </p>
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center justify-between">
                    <span>Activity Timeline</span>
                    <div className="text-sm text-muted-foreground">
                      {totalCount} activities
                    </div>
                  </CardTitle>
                  <CardDescription>
                    Chronological timeline of your JobGenie activities
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-0">
                    {logs.map((log, index) => renderLogItem(log, index))}
                  </div>
                  
                  {/* Load more */}
                  {hasMore && (
                    <div className="text-center pt-6">
                      <Button 
                        variant="outline" 
                        onClick={loadMore}
                        disabled={loadingMore}
                      >
                        {loadingMore ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Loading...
                          </>
                        ) : (
                          <>
                            Load More Activities
                          </>
                        )}
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Analytics Tab */}
          <TabsContent value="analytics" className="space-y-6">
            {stats && (
              <>
                {/* Overview Stats */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                  <Card>
                    <CardContent className="p-6">
                      <div className="flex items-center gap-2">
                        <Activity className="h-5 w-5 text-blue-500" />
                        <div>
                          <p className="text-sm font-medium">Total Activities</p>
                          <p className="text-2xl font-bold">{stats.total_activities}</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card>
                    <CardContent className="p-6">
                      <div className="flex items-center gap-2">
                        <TrendingUp className="h-5 w-5 text-green-500" />
                        <div>
                          <p className="text-sm font-medium">Success Rate</p>
                          <p className="text-2xl font-bold">{stats.success_rate}%</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card>
                    <CardContent className="p-6">
                      <div className="flex items-center gap-2">
                        <Clock className="h-5 w-5 text-purple-500" />
                        <div>
                          <p className="text-sm font-medium">Recent (24h)</p>
                          <p className="text-2xl font-bold">{stats.recent_activity_count}</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card>
                    <CardContent className="p-6">
                      <div className="flex items-center gap-2">
                        <Calendar className="h-5 w-5 text-orange-500" />
                        <div>
                          <p className="text-sm font-medium">Most Active</p>
                          <p className="text-2xl font-bold">
                            {stats.most_active_day || "N/A"}
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </div>

                {/* Activity Breakdown */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <PieChart className="h-5 w-5" />
                        Activities by Type
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        {Object.entries(stats.activities_by_type).map(([type, count]) => {
                          const typeInfo = getActivityTypeInfo(type);
                          const percentage = (count / stats.total_activities * 100).toFixed(1);
                          
                          return (
                            <div key={type} className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <div
                                  className="w-3 h-3 rounded-full"
                                  style={{ backgroundColor: typeInfo.color }}
                                />
                                <span className="text-sm">{typeInfo.label}</span>
                              </div>
                              <div className="text-sm font-medium">
                                {count} ({percentage}%)
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <BarChart3 className="h-5 w-5" />
                        Activities by Priority
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-3">
                        {Object.entries(stats.activities_by_priority).map(([priority, count]) => {
                          const priorityInfo = getPriorityInfo(priority);
                          const percentage = (count / stats.total_activities * 100).toFixed(1);
                          
                          return (
                            <div key={priority} className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <div
                                  className="w-3 h-3 rounded-full"
                                  style={{ backgroundColor: priorityInfo.color }}
                                />
                                <span className="text-sm">{priorityInfo.label}</span>
                              </div>
                              <div className="text-sm font-medium">
                                {count} ({percentage}%)
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </>
            )}
          </TabsContent>
        </Tabs>

        {/* Activity Detail Modal */}
        {selectedLog && (
          <Dialog open={!!selectedLog} onOpenChange={() => setSelectedLog(null)}>
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>{selectedLog.title}</DialogTitle>
                <DialogDescription>
                  Activity details and metadata
                </DialogDescription>
              </DialogHeader>
              
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Type</Label>
                    <p className="text-sm">{getActivityTypeInfo(selectedLog.activity_type).label}</p>
                  </div>
                  <div>
                    <Label>Priority</Label>
                    <p className="text-sm">{getPriorityInfo(selectedLog.priority).label}</p>
                  </div>
                  <div>
                    <Label>Status</Label>
                    <p className="text-sm">{selectedLog.success ? "Success" : "Failed"}</p>
                  </div>
                  <div>
                    <Label>Timestamp</Label>
                    <p className="text-sm">{new Date(selectedLog.timestamp).toLocaleString()}</p>
                  </div>
                </div>
                
                <div>
                  <Label>Description</Label>
                  <p className="text-sm">{selectedLog.description}</p>
                </div>
                
                {selectedLog.tags.length > 0 && (
                  <div>
                    <Label>Tags</Label>
                    <div className="flex gap-1 mt-1 flex-wrap">
                      {selectedLog.tags.map(tag => (
                        <Badge key={tag} variant="outline" className="text-xs">
                          {tag}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
                
                {Object.keys(selectedLog.metadata).length > 0 && (
                  <div>
                    <Label>Metadata</Label>
                    <pre className="text-xs bg-muted p-2 rounded mt-1 overflow-auto max-h-32">
                      {JSON.stringify(selectedLog.metadata, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            </DialogContent>
          </Dialog>
        )}
      </div>
    </PageWrapper>
  );
};

export default ActivityLogs; 