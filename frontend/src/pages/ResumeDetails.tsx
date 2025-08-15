/**
 * Resume Details Page for JobGenie.
 * 
 * Displays detailed resume information including parsed metadata,
 * file information, and available actions for analysis and job matching.
 */

import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getResumeById, deleteResume, type ResumeResponse } from "@/api/resumeApi";
import { toast } from "@/components/ui/use-toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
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
import {
  FileText,
  User,
  Mail,
  Phone,
  MapPin,
  Calendar,
  Award,
  Code,
  Briefcase,
  Download,
  Trash2,
  Search,
  FileOutput,
  Sparkles,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { cn } from "@/lib/utils";

export const ResumeDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [resume, setResume] = useState<ResumeResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDeleting, setIsDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Fetch resume details from API
   */
  const fetchResumeDetails = async () => {
    if (!id) {
      setError('Resume ID not provided');
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      const data = await getResumeById(Number(id));
      setResume(data);
    } catch (error: any) {
      console.error('Error fetching resume:', error);
      setError(error.message || 'Failed to load resume details');
      
      // Show error toast
      toast({
        title: "Failed to load resume",
        description: error.message || "There was an error loading the resume details.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Handle resume deletion
   */
  const handleDelete = async () => {
    if (!resume) return;

    try {
      setIsDeleting(true);
      await deleteResume(resume.id);
      
      toast({
        title: "Resume deleted",
        description: "Your resume has been successfully deleted.",
      });
      
      // Navigate back to upload page
      navigate('/');
    } catch (error: any) {
      console.error('Error deleting resume:', error);
      toast({
        title: "Failed to delete resume",
        description: error.message || "There was an error deleting the resume.",
        variant: "destructive",
      });
    } finally {
      setIsDeleting(false);
    }
  };

  /**
   * Format file size for display
   */
  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  /**
   * Format date for display
   */
  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  /**
   * Get file type badge color
   */
  const getFileTypeBadgeVariant = (fileType: string): "default" | "secondary" | "destructive" | "outline" => {
    if (fileType.includes('pdf')) return 'destructive';
    if (fileType.includes('word') || fileType.includes('document')) return 'default';
    if (fileType.includes('text')) return 'secondary';
    return 'outline';
  };

  /**
   * Get file type display name
   */
  const getFileTypeDisplayName = (fileType: string): string => {
    if (fileType.includes('pdf')) return 'PDF';
    if (fileType.includes('wordprocessingml')) return 'DOCX';
    if (fileType.includes('msword')) return 'DOC';
    if (fileType.includes('text')) return 'TXT';
    return 'Unknown';
  };

  // Load resume data on component mount
  useEffect(() => {
    fetchResumeDetails();
  }, [id]);

  // Loading state
  if (isLoading) {
    return (
      <div className="container max-w-4xl mx-auto py-8 px-4">
        <div className="space-y-6">
          {/* Header skeleton */}
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-4 w-96" />
          </div>

          {/* Cards skeleton */}
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <Skeleton className="h-6 w-32" />
              </CardHeader>
              <CardContent className="space-y-3">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-4 w-1/2" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <Skeleton className="h-6 w-32" />
              </CardHeader>
              <CardContent className="space-y-3">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-4 w-1/2" />
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error || !resume) {
    return (
      <div className="container max-w-4xl mx-auto py-8 px-4">
        <Card>
          <CardContent className="py-8">
            <div className="text-center space-y-4">
              <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
              <div className="space-y-2">
                <h3 className="text-lg font-semibold">Error Loading Resume</h3>
                <p className="text-muted-foreground">
                  {error || 'Resume not found or you do not have permission to view it.'}
                </p>
              </div>
              <div className="flex gap-2 justify-center">
                <Button variant="outline" onClick={() => navigate('/')}>
                  Go Back
                </Button>
                <Button onClick={fetchResumeDetails}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Try Again
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="container max-w-4xl mx-auto py-8 px-4">
      <div className="space-y-6">
        {/* Header */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight">Resume Details</h1>
              <p className="text-muted-foreground">
                View and manage your uploaded resume
              </p>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => navigate('/')}>
                Upload New
              </Button>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button variant="destructive" disabled={isDeleting}>
                    <Trash2 className="h-4 w-4 mr-2" />
                    Delete
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Delete Resume</AlertDialogTitle>
                    <AlertDialogDescription>
                      Are you sure you want to delete this resume? This action cannot be undone.
                      All associated data including analysis results will be permanently removed.
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>
                    <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
                      {isDeleting ? 'Deleting...' : 'Delete Resume'}
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </div>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {/* File Information Card */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                File Information
              </CardTitle>
              <CardDescription>
                Details about your uploaded resume file
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">Filename:</span>
                  <span className="text-sm text-muted-foreground">{resume.filename}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">File Type:</span>
                  <Badge variant={getFileTypeBadgeVariant(resume.file_type)}>
                    {getFileTypeDisplayName(resume.file_type)}
                  </Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">File Size:</span>
                  <span className="text-sm text-muted-foreground">
                    {formatFileSize(resume.file_size)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">Uploaded:</span>
                  <span className="text-sm text-muted-foreground">
                    {formatDate(resume.created_at)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">Status:</span>
                  <Badge variant={resume.parsed ? "default" : "secondary"}>
                    {resume.parsed ? "Parsed Successfully" : "Parsing Failed"}
                  </Badge>
                </div>
              </div>
              
              <Separator />
              
              <Button variant="outline" className="w-full" disabled>
                <Download className="h-4 w-4 mr-2" />
                Download File
              </Button>
            </CardContent>
          </Card>

          {/* Personal Information Card */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <User className="h-5 w-5" />
                Personal Information
              </CardTitle>
              <CardDescription>
                {resume.parsed 
                  ? "Information extracted from your resume"
                  : "Resume parsing incomplete - limited information available"
                }
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {resume.parsed && resume.metadata ? (
                <div className="space-y-3">
                  {resume.metadata.name && (
                    <div className="flex items-center gap-3">
                      <User className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Name</p>
                        <p className="text-sm text-muted-foreground">{resume.metadata.name}</p>
                      </div>
                    </div>
                  )}
                  
                  {resume.metadata.email && (
                    <div className="flex items-center gap-3">
                      <Mail className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Email</p>
                        <p className="text-sm text-muted-foreground">{resume.metadata.email}</p>
                      </div>
                    </div>
                  )}
                  
                  {resume.metadata.phone && (
                    <div className="flex items-center gap-3">
                      <Phone className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Phone</p>
                        <p className="text-sm text-muted-foreground">{resume.metadata.phone}</p>
                      </div>
                    </div>
                  )}
                  
                  {resume.metadata.location && (
                    <div className="flex items-center gap-3">
                      <MapPin className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Location</p>
                        <p className="text-sm text-muted-foreground">{resume.metadata.location}</p>
                      </div>
                    </div>
                  )}
                  
                  {resume.metadata.years_experience !== undefined && (
                    <div className="flex items-center gap-3">
                      <Briefcase className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Experience</p>
                        <p className="text-sm text-muted-foreground">
                          {resume.metadata.years_experience} years
                        </p>
                      </div>
                    </div>
                  )}
                  
                  {resume.metadata.education && (
                    <div className="flex items-center gap-3">
                      <Award className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">Education</p>
                        <p className="text-sm text-muted-foreground">{resume.metadata.education}</p>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-4">
                  <AlertCircle className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
                  <p className="text-sm text-muted-foreground">
                    Resume parsing incomplete. Please try uploading again or contact support.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Skills Section */}
        {resume.parsed && resume.metadata?.skills && resume.metadata.skills.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Code className="h-5 w-5" />
                Skills
              </CardTitle>
              <CardDescription>
                Technical skills and competencies extracted from your resume
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {resume.metadata.skills.map((skill, index) => (
                  <Badge key={index} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Action Cards */}
        <div className="grid gap-4 md:grid-cols-3">
          <Card className="cursor-pointer hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <div className="text-center space-y-2">
                <Sparkles className="h-8 w-8 text-blue-500 mx-auto" />
                <h3 className="font-semibold">AI Insights</h3>
                <p className="text-sm text-muted-foreground">
                  Get personalized recommendations and insights
                </p>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate(`/resume/${id}/insights`)}
                  disabled={!resume.parsed}
                >
                  Generate Insights
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="cursor-pointer hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <div className="text-center space-y-2">
                <Search className="h-8 w-8 text-green-500 mx-auto" />
                <h3 className="font-semibold">Job Matching</h3>
                <p className="text-sm text-muted-foreground">
                  Find jobs that match your profile
                </p>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate(`/resume/${id}/job-matches`)}
                  disabled={!resume.parsed}
                >
                  Find Jobs
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="cursor-pointer hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <div className="text-center space-y-2">
                <FileOutput className="h-8 w-8 text-purple-500 mx-auto" />
                <h3 className="font-semibold">Cover Letters</h3>
                <p className="text-sm text-muted-foreground">
                  Generate tailored cover letters
                </p>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate(`/resume/${id}/cover-letter`)}
                  disabled={!resume.parsed}
                >
                  Create Letter
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}; 