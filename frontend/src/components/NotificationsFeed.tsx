/**
 * Notifications Feed Component for JobGenie Admin Dashboard.
 * 
 * Displays real-time notifications with Firebase integration, advanced filtering,
 * action buttons, and comprehensive state management for admin users.
 */

import React, { useEffect, useState, useCallback, useMemo } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  useNotificationsStore, 
  type Notification, 
  type NotificationType, 
  type NotificationPriority,
  createSystemNotification,
  createUserActivityNotification,
  createJobMatchNotification
} from "@/store/notificationsStore";
import {
  Bell,
  BellRing,
  Check,
  CheckCircle,
  X,
  XCircle,
  AlertCircle,
  Info,
  Zap,
  User,
  Briefcase,
  FileText,
  RefreshCw,
  Filter,
  Search,
  Clock,
  Eye,
  EyeOff,
  Archive,
  Trash2,
  MoreHorizontal,
  ExternalLink
} from "lucide-react";
import { cn } from "@/lib/utils";

interface NotificationsFeedProps {
  userId: string;
  maxItems?: number;
  showFilters?: boolean;
  compact?: boolean;
}

// Mock Firebase integration for notifications
const useMockFirebaseNotifications = (userId: string) => {
  const { addNotification, setConnectionStatus } = useNotificationsStore();
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    // Simulate Firebase connection
    const connectTimeout = setTimeout(() => {
      setIsConnected(true);
      setConnectionStatus({ 
        isConnected: true, 
        isFirebaseAvailable: true,
        lastConnectedAt: new Date(),
        error: null 
      });

      // Generate mock notifications
      const mockNotifications = [
        createSystemNotification(
          "System Maintenance", 
          "Scheduled maintenance will occur tonight from 2-4 AM EST",
          "normal"
        ),
        createUserActivityNotification(
          "user_001",
          "Resume Upload",
          "John Doe uploaded a new resume"
        ),
        createJobMatchNotification(
          "user_002",
          "Senior React Developer",
          "Tech Corp",
          92
        ),
        {
          type: "resume_processed" as NotificationType,
          title: "Resume Analysis Complete",
          message: "AI analysis completed for resume ID #1234",
          priority: "normal" as NotificationPriority,
          category: "ai" as const,
          userId: "user_003",
          metadata: { resumeId: "1234", processingTime: 45 }
        },
        {
          type: "cover_letter_generated" as NotificationType,
          title: "Cover Letter Ready",
          message: "Generated cover letter for Software Engineer position",
          priority: "normal" as NotificationPriority,
          category: "ai" as const,
          userId: "user_001",
          actions: [
            { id: "view", label: "View Letter", action: "view_cover_letter" },
            { id: "download", label: "Download", action: "download_cover_letter" }
          ]
        },
        {
          type: "admin_alert" as NotificationType,
          title: "High Error Rate Detected",
          message: "Resume parsing error rate exceeded 5% threshold",
          priority: "urgent" as NotificationPriority,
          category: "admin" as const,
          metadata: { errorRate: 7.2, threshold: 5.0 }
        }
      ];

      // Add notifications with delay
      mockNotifications.forEach((notification, index) => {
        setTimeout(() => {
          addNotification(notification);
        }, 500 + index * 200);
      });

      // Simulate periodic new notifications
      const interval = setInterval(() => {
        const randomNotifications = [
          createUserActivityNotification(
            `user_${Math.floor(Math.random() * 100)}`,
            "Login",
            "User logged in from new device"
          ),
          createSystemNotification(
            "Backup Complete",
            "Daily database backup completed successfully",
            "low"
          ),
          {
            type: "insights_ready" as NotificationType,
            title: "Resume Insights Generated",
            message: "AI insights are ready for review",
            priority: "normal" as NotificationPriority,
            category: "ai" as const,
            userId: `user_${Math.floor(Math.random() * 100)}`
          }
        ];

        const randomNotification = randomNotifications[Math.floor(Math.random() * randomNotifications.length)];
        addNotification(randomNotification);
      }, 30000); // Every 30 seconds

      return () => clearInterval(interval);
    }, 1500);

    return () => {
      clearTimeout(connectTimeout);
      setConnectionStatus({ isConnected: false });
    };
  }, [userId, addNotification, setConnectionStatus]);

  return { isConnected };
};

export const NotificationsFeed: React.FC<NotificationsFeedProps> = ({
  userId,
  maxItems = 50,
  showFilters = true,
  compact = false
}) => {
  const { isConnected } = useMockFirebaseNotifications(userId);
  
  const { 
    notifications, 
    unreadCount, 
    connectionStatus,
    markAsRead, 
    markAllAsRead, 
    removeNotification,
    clearNotifications,
    getFilteredNotifications,
    setFilters,
    filters
  } = useNotificationsStore();

  const [searchTerm, setSearchTerm] = useState("");
  const [selectedTab, setSelectedTab] = useState<"all" | "unread" | "urgent">("all");
  const [refreshing, setRefreshing] = useState(false);
  const [showSearch, setShowSearch] = useState(false);

  /**
   * Get notification icon and color configuration
   */
  const getNotificationConfig = (notification: Notification) => {
    const configs = {
      info: { icon: Info, color: "text-blue-500", bg: "bg-blue-50", border: "border-blue-200" },
      success: { icon: CheckCircle, color: "text-green-500", bg: "bg-green-50", border: "border-green-200" },
      warning: { icon: AlertCircle, color: "text-yellow-500", bg: "bg-yellow-50", border: "border-yellow-200" },
      error: { icon: XCircle, color: "text-red-500", bg: "bg-red-50", border: "border-red-200" },
      system: { icon: Bell, color: "text-gray-500", bg: "bg-gray-50", border: "border-gray-200" },
      user_activity: { icon: User, color: "text-purple-500", bg: "bg-purple-50", border: "border-purple-200" },
      job_match: { icon: Briefcase, color: "text-indigo-500", bg: "bg-indigo-50", border: "border-indigo-200" },
      resume_processed: { icon: FileText, color: "text-teal-500", bg: "bg-teal-50", border: "border-teal-200" },
      cover_letter_generated: { icon: FileText, color: "text-emerald-500", bg: "bg-emerald-50", border: "border-emerald-200" },
      insights_ready: { icon: Zap, color: "text-amber-500", bg: "bg-amber-50", border: "border-amber-200" },
      admin_alert: { icon: AlertCircle, color: "text-red-600", bg: "bg-red-100", border: "border-red-300" }
    };

    return configs[notification.type] || configs.info;
  };

  /**
   * Get priority badge configuration
   */
  const getPriorityBadge = (priority: NotificationPriority) => {
    switch (priority) {
      case "urgent":
        return { variant: "destructive" as const, label: "Urgent" };
      case "high":
        return { variant: "default" as const, label: "High" };
      case "normal":
        return { variant: "secondary" as const, label: "Normal" };
      case "low":
        return { variant: "outline" as const, label: "Low" };
      default:
        return { variant: "outline" as const, label: "Unknown" };
    }
  };

  /**
   * Format notification timestamp
   */
  const formatTimestamp = (timestamp: number): string => {
    const now = Date.now();
    const diff = now - timestamp;
    
    if (diff < 60000) return "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return new Date(timestamp).toLocaleDateString();
  };

  /**
   * Filter notifications based on tab and search
   */
  const filteredNotifications = useMemo(() => {
    let filtered = getFilteredNotifications();
    
    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(notification =>
        notification.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        notification.message.toLowerCase().includes(searchTerm.toLowerCase()) ||
        notification.type.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    
    // Apply tab filter
    switch (selectedTab) {
      case "unread":
        filtered = filtered.filter(n => !n.isRead);
        break;
      case "urgent":
        filtered = filtered.filter(n => n.priority === "urgent" || n.priority === "high");
        break;
      default:
        break;
    }
    
    return filtered.slice(0, maxItems);
  }, [getFilteredNotifications, searchTerm, selectedTab, maxItems]);

  /**
   * Handle notification action
   */
  const handleNotificationAction = useCallback((notification: Notification, action: string) => {
    switch (action) {
      case "mark_read":
        markAsRead(notification.id);
        break;
      case "remove":
        removeNotification(notification.id);
        break;
      case "view_job":
        // Navigate to job details
        window.open(`/jobs/${notification.metadata?.jobId}`, "_blank");
        break;
      case "quick_apply":
        // Trigger quick apply flow
        console.log("Quick apply triggered for", notification.metadata);
        break;
      default:
        console.log("Unknown action:", action);
    }
  }, [markAsRead, removeNotification]);

  /**
   * Manual refresh handler
   */
  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    // In real implementation, this would trigger a Firebase refresh
    await new Promise(resolve => setTimeout(resolve, 1000));
    setRefreshing(false);
  }, []);

  /**
   * Handle bulk actions
   */
  const handleMarkAllAsRead = useCallback(() => {
    markAllAsRead();
  }, [markAllAsRead]);

  const handleClearOld = useCallback(() => {
    const weekAgo = Date.now() - 7 * 24 * 60 * 60 * 1000;
    clearNotifications(weekAgo);
  }, [clearNotifications]);

  // Loading state
  if (!isConnected && connectionStatus.isConnected === false) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5" />
            Notifications
          </CardTitle>
          <CardDescription>Real-time system notifications</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="flex items-start gap-3 p-3 rounded-lg border">
                <Skeleton className="h-8 w-8 rounded-full flex-shrink-0" />
                <div className="space-y-2 flex-1">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-3 w-1/2" />
                </div>
                <Skeleton className="h-5 w-16" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5" />
              Notifications
              {unreadCount > 0 && (
                <Badge variant="destructive" className="text-xs">
                  {unreadCount}
                </Badge>
              )}
            </CardTitle>
            <CardDescription>Real-time system notifications and alerts</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowSearch(!showSearch)}
            >
              <Search className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleRefresh}
              disabled={refreshing}
            >
              <RefreshCw className={cn("h-4 w-4", refreshing && "animate-spin")} />
            </Button>
          </div>
        </div>

        {/* Search */}
        {showSearch && (
          <div className="relative">
            <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              type="text"
              placeholder="Search notifications..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-8 pr-4 py-2 text-sm border rounded-md bg-background"
            />
          </div>
        )}

        {/* Quick Actions */}
        <div className="flex gap-2 flex-wrap">
          <Button variant="outline" size="sm" onClick={handleMarkAllAsRead}>
            <CheckCircle className="h-3 w-3 mr-1" />
            Mark All Read
          </Button>
          <Button variant="outline" size="sm" onClick={handleClearOld}>
            <Archive className="h-3 w-3 mr-1" />
            Clear Old
          </Button>
        </div>
      </CardHeader>

      <CardContent>
        {/* Tabs */}
        <Tabs value={selectedTab} onValueChange={(value) => setSelectedTab(value as any)}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="all" className="flex items-center gap-1">
              All
              <Badge variant="outline" className="text-xs">
                {notifications.length}
              </Badge>
            </TabsTrigger>
            <TabsTrigger value="unread" className="flex items-center gap-1">
              Unread
              {unreadCount > 0 && (
                <Badge variant="destructive" className="text-xs">
                  {unreadCount}
                </Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="urgent" className="flex items-center gap-1">
              Urgent
              <Badge variant="destructive" className="text-xs">
                {notifications.filter(n => n.priority === "urgent" || n.priority === "high").length}
              </Badge>
            </TabsTrigger>
          </TabsList>

          <TabsContent value={selectedTab} className="mt-4">
            <ScrollArea className="h-96">
              <div className="space-y-3">
                {filteredNotifications.length === 0 ? (
                  <div className="text-center py-8 space-y-2">
                    <Bell className="h-8 w-8 text-muted-foreground mx-auto" />
                    <p className="text-sm text-muted-foreground">
                      {searchTerm 
                        ? "No notifications match your search" 
                        : selectedTab === "unread" 
                          ? "No unread notifications"
                          : "No notifications"}
                    </p>
                  </div>
                ) : (
                  filteredNotifications.map((notification, index) => {
                    const config = getNotificationConfig(notification);
                    const priorityBadge = getPriorityBadge(notification.priority);
                    const NotificationIcon = config.icon;

                    return (
                      <div key={notification.id}>
                        <div className={cn(
                          "p-3 rounded-lg border transition-colors hover:bg-muted/50",
                          !notification.isRead && "bg-blue-50/50 border-blue-200",
                          config.border
                        )}>
                          <div className="flex items-start gap-3">
                            {/* Icon */}
                            <div className={cn(
                              "flex-shrink-0 h-8 w-8 rounded-full flex items-center justify-center",
                              config.bg
                            )}>
                              <NotificationIcon className={cn("h-4 w-4", config.color)} />
                            </div>

                            {/* Content */}
                            <div className="flex-1 min-w-0">
                              <div className="flex items-start justify-between gap-2">
                                <div className="space-y-1 flex-1">
                                  <div className="flex items-center gap-2">
                                    <p className={cn(
                                      "text-sm font-medium",
                                      !notification.isRead && "font-semibold"
                                    )}>
                                      {notification.title}
                                    </p>
                                    {!notification.isRead && (
                                      <div className="h-2 w-2 bg-blue-500 rounded-full flex-shrink-0" />
                                    )}
                                  </div>
                                  <p className="text-sm text-muted-foreground">
                                    {notification.message}
                                  </p>
                                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                                    <Clock className="h-3 w-3" />
                                    <span>{formatTimestamp(notification.timestamp)}</span>
                                    <Badge {...priorityBadge} className="text-xs">
                                      {priorityBadge.label}
                                    </Badge>
                                    {notification.category && (
                                      <Badge variant="outline" className="text-xs">
                                        {notification.category}
                                      </Badge>
                                    )}
                                  </div>
                                </div>

                                {/* Actions */}
                                <div className="flex items-center gap-1 flex-shrink-0">
                                  {!notification.isRead && (
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      onClick={() => handleNotificationAction(notification, "mark_read")}
                                    >
                                      <Check className="h-3 w-3" />
                                    </Button>
                                  )}
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleNotificationAction(notification, "remove")}
                                  >
                                    <X className="h-3 w-3" />
                                  </Button>
                                </div>
                              </div>

                              {/* Notification Actions */}
                              {notification.actions && notification.actions.length > 0 && (
                                <div className="mt-2 flex gap-2">
                                  {notification.actions.map((action) => (
                                    <Button
                                      key={action.id}
                                      variant={action.variant || "outline"}
                                      size="sm"
                                      onClick={() => handleNotificationAction(notification, action.action)}
                                    >
                                      {action.label}
                                      <ExternalLink className="h-3 w-3 ml-1" />
                                    </Button>
                                  ))}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>
                        {index < filteredNotifications.length - 1 && <Separator />}
                      </div>
                    );
                  })
                )}
              </div>
            </ScrollArea>
          </TabsContent>
        </Tabs>

        {/* Connection Status */}
        <div className="mt-4 pt-4 border-t">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <div className="flex items-center gap-2">
              <div className={cn(
                "h-2 w-2 rounded-full",
                connectionStatus.isConnected ? "bg-green-500" : "bg-red-500"
              )} />
              <span>
                {connectionStatus.isConnected ? "Real-time updates active" : "Disconnected"}
              </span>
            </div>
            {connectionStatus.lastConnectedAt && (
              <span>
                Last sync: {connectionStatus.lastConnectedAt.toLocaleTimeString()}
              </span>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}; 