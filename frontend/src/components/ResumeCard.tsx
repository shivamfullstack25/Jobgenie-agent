/**
 * Resume Card Component for JobGenie Frontend.
 * 
 * Displays individual resume information with actions, metadata, and status
 * in a beautiful card layout with modern UI patterns.
 */

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { 
  MoreVertical, 
  Download, 
  Edit3, 
  Trash2, 
  Star, 
  FileText, 
  Calendar, 
  Tag, 
  BarChart3, 
  CheckCircle2,
  Clock,
  Eye,
  Share2,
  File,
  Brain
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { UserResume } from "@/api/resumeApi";

interface ResumeCardProps {
  resume: UserResume;
  onSetDefault?: (resumeId: string) => Promise<void>;
  onDelete?: (resumeId: string) => Promise<void>;
  onDownload?: (resumeId: string, filename: string) => Promise<void>;
  onEdit?: (resume: UserResume) => void;
  onView?: (resume: UserResume) => void;
  className?: string;
  showActions?: boolean;
  compact?: boolean;
}

export const ResumeCard: React.FC<ResumeCardProps> = ({
  resume,
  onSetDefault,
  onDelete,
  onDownload,
  onEdit,
  onView,
  className,
  showActions = true,
  compact = false
}) => {
  const [isLoading, setIsLoading] = useState(false);
  const [actionType, setActionType] = useState<string | null>(null);

  // Format date helper
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  // Get file icon based on extension
  const getFileIcon = (extension: string) => {
    switch (extension.toLowerCase()) {
      case 'pdf':
        return <FileText className="h-5 w-5 text-red-500" />;
      case 'doc':
      case 'docx':
        return <File className="h-5 w-5 text-blue-500" />;
      case 'txt':
        return <FileText className="h-5 w-5 text-gray-500" />;
      case 'rtf':
        return <FileText className="h-5 w-5 text-purple-500" />;
      default:
        return <File className="h-5 w-5 text-gray-500" />;
    }
  };

  // Handle actions with loading states
  const handleAction = async (action: () => Promise<void>, type: string) => {
    setIsLoading(true);
    setActionType(type);
    try {
      await action();
    } catch (error: any) {
      toast({
        title: "Action failed",
        description: error.message || "Something went wrong",
        variant: "destructive"
      });
    } finally {
      setIsLoading(false);
      setActionType(null);
    }
  };

  const handleSetDefault = () => {
    if (onSetDefault) {
      handleAction(() => onSetDefault(resume.id), 'default');
    }
  };

  const handleDelete = () => {
    if (onDelete) {
      handleAction(() => onDelete(resume.id), 'delete');
    }
  };

  const handleDownload = () => {
    if (onDownload) {
      handleAction(() => onDownload(resume.id, resume.filename), 'download');
    }
  };

  const handleEdit = () => {
    if (onEdit) {
      onEdit(resume);
    }
  };

  const handleView = () => {
    if (onView) {
      onView(resume);
    }
  };

  if (compact) {
    return (
      <Card className={cn("hover:shadow-md transition-all duration-200", className)}>
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3 flex-1 min-w-0">
              {getFileIcon(resume.file_extension)}
              <div className="flex-1 min-w-0">
                <h3 className="font-medium truncate">{resume.filename}</h3>
                <p className="text-sm text-muted-foreground">
                  {formatDate(resume.uploaded_at)}
                </p>
              </div>
              {resume.is_default && (
                <Badge variant="default" className="shrink-0">
                  <Star className="h-3 w-3 mr-1" />
                  Default
                </Badge>
              )}
            </div>
            
            {showActions && (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="sm">
                    <MoreVertical className="h-4 w-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onClick={handleView}>
                    <Eye className="mr-2 h-4 w-4" />
                    View Details
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleDownload}>
                    <Download className="mr-2 h-4 w-4" />
                    Download
                  </DropdownMenuItem>
                  {!resume.is_default && (
                    <DropdownMenuItem onClick={handleSetDefault}>
                      <Star className="mr-2 h-4 w-4" />
                      Set as Default
                    </DropdownMenuItem>
                  )}
                  <DropdownMenuSeparator />
                  <DropdownMenuItem 
                    onClick={handleEdit}
                    className="text-blue-600"
                  >
                    <Edit3 className="mr-2 h-4 w-4" />
                    Edit
                  </DropdownMenuItem>
                  <DropdownMenuItem 
                    onClick={handleDelete}
                    className="text-red-600"
                  >
                    <Trash2 className="mr-2 h-4 w-4" />
                    Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            )}
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className={cn(
      "hover:shadow-lg transition-all duration-200 group",
      "border-l-4 border-l-transparent hover:border-l-primary",
      resume.is_default && "ring-2 ring-primary/20 border-l-primary",
      className
    )}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-start gap-3 flex-1 min-w-0">
            {getFileIcon(resume.file_extension)}
            <div className="flex-1 min-w-0">
              <CardTitle className="text-lg truncate flex items-center gap-2">
                {resume.filename}
                {resume.is_default && (
                  <Badge variant="default" className="shrink-0">
                    <Star className="h-3 w-3 mr-1" />
                    Default
                  </Badge>
                )}
              </CardTitle>
              <CardDescription className="flex items-center gap-4 mt-1">
                <span className="flex items-center gap-1">
                  <Calendar className="h-3 w-3" />
                  {formatDate(resume.uploaded_at)}
                </span>
                <span className="flex items-center gap-1">
                  <FileText className="h-3 w-3" />
                  {resume.file_size_mb} MB
                </span>
                {resume.is_analyzed && (
                  <span className="flex items-center gap-1 text-green-600">
                    <Brain className="h-3 w-3" />
                    Analyzed
                  </span>
                )}
              </CardDescription>
            </div>
          </div>
          
          {showActions && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button 
                  variant="ghost" 
                  size="sm"
                  disabled={isLoading}
                  className="opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <DropdownMenuItem onClick={handleView}>
                  <Eye className="mr-2 h-4 w-4" />
                  View Details
                </DropdownMenuItem>
                <DropdownMenuItem 
                  onClick={handleDownload}
                  disabled={isLoading && actionType === 'download'}
                >
                  <Download className="mr-2 h-4 w-4" />
                  Download
                </DropdownMenuItem>
                <DropdownMenuItem>
                  <Share2 className="mr-2 h-4 w-4" />
                  Share Link
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {!resume.is_default && (
                  <DropdownMenuItem 
                    onClick={handleSetDefault}
                    disabled={isLoading && actionType === 'default'}
                  >
                    <Star className="mr-2 h-4 w-4" />
                    Set as Default
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem 
                  onClick={handleEdit}
                  className="text-blue-600"
                >
                  <Edit3 className="mr-2 h-4 w-4" />
                  Edit Details
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <AlertDialog>
                  <AlertDialogTrigger asChild>
                    <DropdownMenuItem 
                      onSelect={(e) => e.preventDefault()}
                      className="text-red-600 focus:text-red-600"
                    >
                      <Trash2 className="mr-2 h-4 w-4" />
                      Delete Resume
                    </DropdownMenuItem>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>Delete Resume</AlertDialogTitle>
                      <AlertDialogDescription>
                        Are you sure you want to delete "{resume.filename}"? This action cannot be undone.
                      </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                      <AlertDialogCancel>Cancel</AlertDialogCancel>
                      <AlertDialogAction 
                        onClick={handleDelete}
                        className="bg-red-600 hover:bg-red-700"
                        disabled={isLoading && actionType === 'delete'}
                      >
                        Delete
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Description */}
        {resume.description && (
          <p className="text-sm text-muted-foreground line-clamp-2">
            {resume.description}
          </p>
        )}

        {/* Tags */}
        {resume.tags && resume.tags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            <Tag className="h-3 w-3 text-muted-foreground mt-1 mr-1 shrink-0" />
            {resume.tags.slice(0, 4).map((tag, index) => (
              <Badge 
                key={index} 
                variant="secondary" 
                className="text-xs px-2 py-1"
              >
                {tag}
              </Badge>
            ))}
            {resume.tags.length > 4 && (
              <Badge variant="outline" className="text-xs px-2 py-1">
                +{resume.tags.length - 4} more
              </Badge>
            )}
          </div>
        )}

        {/* Skills (if analyzed) */}
        {resume.is_analyzed && resume.skills_extracted && resume.skills_extracted.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center gap-1 text-sm font-medium">
              <Brain className="h-4 w-4" />
              Extracted Skills
            </div>
            <div className="flex flex-wrap gap-1">
              {resume.skills_extracted.slice(0, 3).map((skill, index) => (
                <Badge 
                  key={index} 
                  variant="outline" 
                  className="text-xs px-2 py-1 bg-green-50 border-green-200 text-green-700"
                >
                  {skill}
                </Badge>
              ))}
              {resume.skills_extracted.length > 3 && (
                <Badge variant="outline" className="text-xs px-2 py-1">
                  +{resume.skills_extracted.length - 3} more
                </Badge>
              )}
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="flex items-center justify-between text-sm text-muted-foreground pt-2 border-t">
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1">
              <BarChart3 className="h-3 w-3" />
              {resume.application_count} applications
            </span>
            <span className="flex items-center gap-1">
              <Download className="h-3 w-3" />
              {resume.download_count} downloads
            </span>
          </div>
          
          {resume.last_used_at && (
            <span className="flex items-center gap-1">
              <Clock className="h-3 w-3" />
              Last used {formatDate(resume.last_used_at)}
            </span>
          )}
        </div>

        {/* Action Buttons */}
        {showActions && (
          <div className="flex gap-2 pt-2">
            <Button 
              variant="outline" 
              size="sm" 
              onClick={handleView}
              className="flex-1"
            >
              <Eye className="mr-2 h-4 w-4" />
              View
            </Button>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={handleDownload}
              disabled={isLoading && actionType === 'download'}
            >
              <Download className="mr-2 h-4 w-4" />
              Download
            </Button>
            {!resume.is_default && (
              <Button 
                variant="default" 
                size="sm" 
                onClick={handleSetDefault}
                disabled={isLoading && actionType === 'default'}
              >
                <Star className="mr-2 h-4 w-4" />
                Set Default
              </Button>
            )}
          </div>
        )}

        {/* Status Indicators */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {resume.is_active ? (
              <Badge variant="outline" className="text-green-600 border-green-200">
                <CheckCircle2 className="h-3 w-3 mr-1" />
                Active
              </Badge>
            ) : (
              <Badge variant="outline" className="text-gray-500 border-gray-200">
                <Clock className="h-3 w-3 mr-1" />
                Inactive
              </Badge>
            )}
            
            {resume.is_analyzed ? (
              <Badge variant="outline" className="text-blue-600 border-blue-200">
                <Brain className="h-3 w-3 mr-1" />
                AI Analyzed
              </Badge>
            ) : (
              <Badge variant="outline" className="text-orange-600 border-orange-200">
                <Clock className="h-3 w-3 mr-1" />
                Processing
              </Badge>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

export default ResumeCard; 