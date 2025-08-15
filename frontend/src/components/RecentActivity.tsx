import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { 
  FileText, 
  Clock, 
  RefreshCw, 
  CheckCircle, 
  XCircle,
  User,
  Calendar
} from "lucide-react";
import { cn } from "@/lib/utils";
import { getRecentResumes, RecentResume } from "@/api/adminApi";

interface RecentActivityProps {
  limit?: number;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

export const RecentActivity = ({ 
  limit = 10, 
  autoRefresh = true,
  refreshInterval = 60000 
}: RecentActivityProps) => {
  const { 
    data: resumes, 
    isLoading, 
    error, 
    refetch 
  } = useQuery<RecentResume[]>({
    queryKey: ["recent-resumes", limit],
    queryFn: () => getRecentResumes(limit),
    refetchInterval: autoRefresh ? refreshInterval : false,
    refetchOnWindowFocus: false,
  });

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    
    if (diff < 60000) return "Just now";
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return date.toLocaleDateString();
  };

  const getFileTypeIcon = (contentType: string) => {
    if (contentType.includes("pdf")) return "📄";
    if (contentType.includes("word") || contentType.includes("document")) return "📝";
    if (contentType.includes("text")) return "📄";
    return "📎";
  };

  const getFileTypeColor = (contentType: string) => {
    if (contentType.includes("pdf")) return "text-red-600";
    if (contentType.includes("word") || contentType.includes("document")) return "text-blue-600";
    if (contentType.includes("text")) return "text-green-600";
    return "text-gray-600";
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Clock className="h-5 w-5" />
            Recent Activity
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
            <p className="text-sm text-muted-foreground">Failed to load recent activity</p>
          </div>
        ) : isLoading ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-3">
                <div className="w-8 h-8 bg-muted animate-pulse rounded" />
                <div className="space-y-1 flex-1">
                  <div className="h-4 w-3/4 bg-muted animate-pulse rounded" />
                  <div className="h-3 w-1/2 bg-muted animate-pulse rounded" />
                </div>
                <div className="w-16 h-6 bg-muted animate-pulse rounded" />
              </div>
            ))}
          </div>
        ) : !resumes || resumes.length === 0 ? (
          <div className="text-center py-8">
            <FileText className="mx-auto h-8 w-8 text-muted-foreground" />
            <p className="text-sm text-muted-foreground mt-2">No recent activity</p>
          </div>
        ) : (
          <ScrollArea className="h-[400px]">
            <div className="space-y-3">
              {resumes.map((resume) => (
                <div
                  key={resume.id}
                  className="flex items-start gap-3 p-3 rounded-lg border hover:bg-muted/50 transition-colors"
                >
                  <div className="flex items-center justify-center w-8 h-8 rounded-full bg-muted">
                    <span className="text-sm">
                      {getFileTypeIcon(resume.content_type)}
                    </span>
                  </div>
                  
                  <div className="flex-1 min-w-0 space-y-1">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium truncate">
                        {resume.filename}
                      </p>
                      <Badge 
                        variant={resume.parsed ? "default" : "secondary"}
                        className="text-xs"
                      >
                        {resume.parsed ? (
                          <CheckCircle className="w-3 h-3 mr-1" />
                        ) : (
                          <XCircle className="w-3 h-3 mr-1" />
                        )}
                        {resume.parsed ? "Parsed" : "Failed"}
                      </Badge>
                    </div>
                    
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <FileText className="w-3 h-3" />
                        {formatFileSize(resume.size_bytes)}
                      </span>
                      
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {formatTimestamp(resume.uploaded_at)}
                      </span>
                    </div>
                    
                    {resume.name && (
                      <div className="flex items-center gap-1 text-xs text-muted-foreground">
                        <User className="w-3 h-3" />
                        <span>{resume.name}</span>
                        {resume.email && (
                          <span className="text-muted-foreground/60">
                            • {resume.email}
                          </span>
                        )}
                      </div>
                    )}
                    
                    {resume.skills_count && resume.skills_count > 0 && (
                      <div className="text-xs text-muted-foreground">
                        {resume.skills_count} skills identified
                        {resume.years_experience && (
                          <span> • {resume.years_experience} years experience</span>
                        )}
                      </div>
                    )}
                  </div>
                  
                  <div className="text-right">
                    <p className="text-xs text-muted-foreground font-mono">
                      #{resume.id}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}; 