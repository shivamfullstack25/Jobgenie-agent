/**
 * Presence List Component for JobGenie Admin Dashboard.
 * 
 * Displays real-time user presence information with Firebase integration,
 * status indicators, activity tracking, and comprehensive error handling.
 */

import React, { useEffect, useState, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { useNotificationsStore, type UserPresence, type PresenceStatus } from "@/store/notificationsStore";
import { 
  Users, 
  Circle, 
  Clock, 
  MapPin, 
  Monitor, 
  RefreshCw, 
  AlertCircle,
  Eye,
  EyeOff,
  Search,
  User,
  Calendar,
  Activity
} from "lucide-react";
import { cn } from "@/lib/utils";

// Mock Firebase integration - replace with actual Firebase when available
const useMockFirebasePresence = () => {
  const { setOnlineUsers, setConnectionStatus } = useNotificationsStore();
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

      // Generate mock users
      const mockUsers: UserPresence[] = [
        {
          userId: "admin",
          email: "admin@jobgenie.com",
          fullName: "Admin User",
          status: "online",
          lastSeen: Date.now(),
          currentPage: "/admin/dashboard",
          metadata: {
            browser: "Chrome",
            os: "Windows",
            location: "Dashboard",
            sessionId: "sess_admin_123"
          }
        },
        {
          userId: "user_001",
          email: "john.doe@example.com", 
          fullName: "John Doe",
          status: "online",
          lastSeen: Date.now() - 5000,
          currentPage: "/resume/123/insights",
          metadata: {
            browser: "Firefox",
            os: "macOS",
            location: "Resume Insights",
            resumeId: "123",
            sessionId: "sess_001_456"
          }
        },
        {
          userId: "user_002",
          email: "jane.smith@example.com",
          fullName: "Jane Smith", 
          status: "away",
          lastSeen: Date.now() - 300000, // 5 minutes ago
          currentPage: "/job-matches",
          metadata: {
            browser: "Safari",
            os: "iOS",
            location: "Job Matches",
            sessionId: "sess_002_789"
          }
        },
        {
          userId: "user_003",
          email: "mike.wilson@example.com",
          fullName: "Mike Wilson",
          status: "busy",
          lastSeen: Date.now() - 60000, // 1 minute ago
          currentPage: "/cover-letter",
          metadata: {
            browser: "Edge",
            os: "Windows",
            location: "Cover Letter",
            sessionId: "sess_003_012"
          }
        },
        {
          userId: "user_004",
          email: "sarah.brown@example.com",
          fullName: "Sarah Brown",
          status: "offline",
          lastSeen: Date.now() - 1800000, // 30 minutes ago
          currentPage: "/resume/upload",
          metadata: {
            browser: "Chrome",
            os: "Android",
            location: "Resume Upload",
            sessionId: "sess_004_345"
          }
        }
      ];

      setOnlineUsers(mockUsers);
    }, 1000);

    return () => {
      clearTimeout(connectTimeout);
      setConnectionStatus({ isConnected: false });
    };
  }, [setOnlineUsers, setConnectionStatus]);

  return { isConnected };
};

export const PresenceList: React.FC = () => {
  const { isConnected } = useMockFirebasePresence();
  const onlineUsers = useNotificationsStore(state => Array.from(state.onlineUsers.values()));
  const connectionStatus = useNotificationsStore(state => state.connectionStatus);
  
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<PresenceStatus | "all">("all");
  const [showOffline, setShowOffline] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  /**
   * Get status badge configuration
   */
  const getStatusBadge = (status: PresenceStatus) => {
    switch (status) {
      case "online":
        return {
          variant: "default" as const,
          color: "text-green-600",
          bg: "bg-green-100",
          icon: Circle,
          label: "Online"
        };
      case "away":
        return {
          variant: "secondary" as const,
          color: "text-yellow-600", 
          bg: "bg-yellow-100",
          icon: Clock,
          label: "Away"
        };
      case "busy":
        return {
          variant: "destructive" as const,
          color: "text-red-600",
          bg: "bg-red-100", 
          icon: Activity,
          label: "Busy"
        };
      case "offline":
        return {
          variant: "outline" as const,
          color: "text-gray-400",
          bg: "bg-gray-100",
          icon: Circle,
          label: "Offline"
        };
      default:
        return {
          variant: "outline" as const,
          color: "text-gray-400",
          bg: "bg-gray-100",
          icon: Circle,
          label: "Unknown"
        };
    }
  };

  /**
   * Format last seen time
   */
  const formatLastSeen = (timestamp: number): string => {
    const now = Date.now();
    const diff = now - timestamp;
    
    if (diff < 60000) return "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return `${Math.floor(diff / 86400000)}d ago`;
  };

  /**
   * Filter users based on search and status
   */
  const filteredUsers = onlineUsers.filter(user => {
    const matchesSearch = !searchTerm || 
      user.fullName?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.userId.toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesStatus = statusFilter === "all" || user.status === statusFilter;
    const shouldShow = showOffline || user.status !== "offline";
    
    return matchesSearch && matchesStatus && shouldShow;
  });

  /**
   * Get user counts by status
   */
  const statusCounts = onlineUsers.reduce((acc, user) => {
    acc[user.status] = (acc[user.status] || 0) + 1;
    return acc;
  }, {} as Record<PresenceStatus, number>);

  /**
   * Manual refresh handler
   */
  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    // In real implementation, this would trigger a Firebase refresh
    await new Promise(resolve => setTimeout(resolve, 1000));
    setRefreshing(false);
  }, []);

  // Loading state
  if (!isConnected && connectionStatus.isConnected === false) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            User Presence
          </CardTitle>
          <CardDescription>Real-time user activity and status</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="flex items-center gap-3">
                <Skeleton className="h-8 w-8 rounded-full" />
                <div className="space-y-1 flex-1">
                  <Skeleton className="h-4 w-32" />
                  <Skeleton className="h-3 w-24" />
                </div>
                <Skeleton className="h-5 w-16" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  // Error state
  if (connectionStatus.error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5" />
            User Presence
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 space-y-4">
            <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
            <div className="space-y-2">
              <h3 className="text-lg font-semibold">Connection Error</h3>
              <p className="text-sm text-muted-foreground">
                {connectionStatus.error}
              </p>
            </div>
            <Button onClick={handleRefresh} variant="outline">
              <RefreshCw className="h-4 w-4 mr-2" />
              Retry Connection
            </Button>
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
              <Users className="h-5 w-5" />
              User Presence
              <Badge variant="outline">{onlineUsers.length}</Badge>
            </CardTitle>
            <CardDescription>Real-time user activity and status</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowOffline(!showOffline)}
            >
              {showOffline ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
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

        {/* Status Summary */}
        <div className="flex gap-2 flex-wrap">
          <Badge 
            variant={statusFilter === "all" ? "default" : "outline"}
            className="cursor-pointer"
            onClick={() => setStatusFilter("all")}
          >
            All {onlineUsers.length}
          </Badge>
          {Object.entries(statusCounts).map(([status, count]) => {
            const config = getStatusBadge(status as PresenceStatus);
            return (
              <Badge
                key={status}
                variant={statusFilter === status ? "default" : "outline"}
                className="cursor-pointer"
                onClick={() => setStatusFilter(status as PresenceStatus)}
              >
                <Circle className={cn("h-2 w-2 mr-1", config.color)} />
                {config.label} {count}
              </Badge>
            );
          })}
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search users..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-8 pr-4 py-2 text-sm border rounded-md bg-background"
          />
        </div>
      </CardHeader>

      <CardContent>
        <ScrollArea className="h-96">
          <div className="space-y-3">
            {filteredUsers.length === 0 ? (
              <div className="text-center py-8 space-y-2">
                <User className="h-8 w-8 text-muted-foreground mx-auto" />
                <p className="text-sm text-muted-foreground">
                  {searchTerm ? "No users match your search" : "No users online"}
                </p>
              </div>
            ) : (
              filteredUsers.map((user, index) => {
                const config = getStatusBadge(user.status);
                const StatusIcon = config.icon;

                return (
                  <div key={user.userId}>
                    <div className="flex items-center gap-3 p-3 rounded-lg hover:bg-muted/50 transition-colors">
                      {/* Avatar */}
                      <div className="relative">
                        <div className="h-8 w-8 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-white text-sm font-medium">
                          {user.fullName?.charAt(0) || user.userId.charAt(0).toUpperCase()}
                        </div>
                        <div className={cn(
                          "absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-white",
                          config.bg
                        )}>
                          <StatusIcon className={cn("h-2 w-2", config.color)} />
                        </div>
                      </div>

                      {/* User Info */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="text-sm font-medium truncate">
                            {user.fullName || user.userId}
                          </p>
                          <Badge variant={config.variant} className="text-xs">
                            {config.label}
                          </Badge>
                        </div>
                        <div className="space-y-1">
                          <p className="text-xs text-muted-foreground truncate">
                            {user.email}
                          </p>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Clock className="h-3 w-3" />
                            <span>{formatLastSeen(user.lastSeen)}</span>
                            {user.metadata?.location && (
                              <>
                                <Separator orientation="vertical" className="h-3" />
                                <MapPin className="h-3 w-3" />
                                <span className="truncate">{user.metadata.location}</span>
                              </>
                            )}
                          </div>
                          {user.metadata && (
                            <div className="flex items-center gap-2 text-xs text-muted-foreground">
                              <Monitor className="h-3 w-3" />
                              <span>
                                {user.metadata.browser} on {user.metadata.os}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                    {index < filteredUsers.length - 1 && <Separator />}
                  </div>
                );
              })
            )}
          </div>
        </ScrollArea>

        {/* Connection Status */}
        <div className="mt-4 pt-4 border-t">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <div className="flex items-center gap-2">
              <Circle className={cn(
                "h-2 w-2",
                connectionStatus.isConnected ? "text-green-500" : "text-red-500"
              )} />
              <span>
                {connectionStatus.isConnected ? "Connected" : "Disconnected"}
              </span>
            </div>
            {connectionStatus.lastConnectedAt && (
              <div className="flex items-center gap-1">
                <Calendar className="h-3 w-3" />
                <span>
                  Last update: {connectionStatus.lastConnectedAt.toLocaleTimeString()}
                </span>
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}; 