import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { 
  Database, 
  Flame, 
  RefreshCw, 
  CheckCircle, 
  XCircle, 
  AlertTriangle 
} from "lucide-react";
import { cn } from "@/lib/utils";
import { getSystemHealth, SystemHealth } from "@/api/adminApi";

interface SystemHealthCardProps {
  autoRefresh?: boolean;
  refreshInterval?: number;
}

export const SystemHealthCard = ({ 
  autoRefresh = true, 
  refreshInterval = 30000 
}: SystemHealthCardProps) => {
  const { 
    data: health, 
    isLoading, 
    error, 
    refetch,
    dataUpdatedAt 
  } = useQuery<SystemHealth>({
    queryKey: ["system-health"],
    queryFn: getSystemHealth,
    refetchInterval: autoRefresh ? refreshInterval : false,
    refetchOnWindowFocus: false,
  });

  const getStatusIcon = (status: string, connected: boolean) => {
    if (status === "healthy" && connected) {
      return <CheckCircle className="h-4 w-4 text-green-600" />;
    } else if (status === "unhealthy" || !connected) {
      return <XCircle className="h-4 w-4 text-red-600" />;
    } else {
      return <AlertTriangle className="h-4 w-4 text-yellow-600" />;
    }
  };

  const getStatusBadge = (status: string, connected: boolean) => {
    if (status === "healthy" && connected) {
      return <Badge variant="default" className="bg-green-100 text-green-800">Healthy</Badge>;
    } else if (status === "unhealthy" || !connected) {
      return <Badge variant="destructive">Unhealthy</Badge>;
    } else {
      return <Badge variant="secondary">Unknown</Badge>;
    }
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  const formatLastUpdated = (timestamp: number) => {
    const now = Date.now();
    const diff = now - timestamp;
    
    if (diff < 60000) return "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    return formatTimestamp(new Date(timestamp).toISOString());
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Database className="h-5 w-5" />
            System Health
          </CardTitle>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => refetch()}
            disabled={isLoading}
            className="h-8 w-8 p-0"
          >
            <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
          </Button>
        </div>
      </CardHeader>
      
      <CardContent>
        {error ? (
          <div className="text-center py-4">
            <XCircle className="mx-auto h-8 w-8 text-red-600 mb-2" />
            <p className="text-sm text-muted-foreground">Failed to load system health</p>
          </div>
        ) : isLoading && !health ? (
          <div className="space-y-4">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 bg-muted animate-pulse rounded" />
                  <div className="h-4 w-16 bg-muted animate-pulse rounded" />
                </div>
                <div className="h-6 w-16 bg-muted animate-pulse rounded" />
              </div>
            ))}
          </div>
        ) : health ? (
          <div className="space-y-4">
            {/* Database Health */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {getStatusIcon(health.database.status, health.database.connected)}
                <span className="text-sm font-medium">Database</span>
              </div>
              {getStatusBadge(health.database.status, health.database.connected)}
            </div>

            {/* Firebase Health */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Flame className="h-4 w-4 text-orange-600" />
                <span className="text-sm font-medium">Firebase</span>
              </div>
              {getStatusBadge(health.firebase.status, health.firebase.connected)}
            </div>

            {/* Presence Cleanup Info */}
            {health.presence && (
              <div className="pt-2 border-t">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>Stale entries cleaned</span>
                  <span>{health.presence.cleaned_stale_entries}</span>
                </div>
              </div>
            )}

            {/* Last Updated */}
            <div className="pt-2 border-t">
              <div className="flex items-center justify-between text-xs text-muted-foreground">
                <span>Last updated</span>
                <span>
                  {dataUpdatedAt ? formatLastUpdated(dataUpdatedAt) : "Never"}
                </span>
              </div>
              {health.timestamp && (
                <div className="flex items-center justify-between text-xs text-muted-foreground mt-1">
                  <span>Server time</span>
                  <span>{formatTimestamp(health.timestamp)}</span>
                </div>
              )}
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}; 