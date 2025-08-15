/**
 * Cover Letter Generator Page for JobGenie.
 * 
 * Allows users to generate AI-powered cover letters tailored to specific job descriptions
 * with comprehensive editing, formatting, and export capabilities.
 */

import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { createCoverLetter, getResumeById } from "@/api/resumeApi";
import { toast } from "@/components/ui/use-toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import { Label } from "@/components/ui/label";
import {
  AlertCircle,
  ArrowLeft,
  FileText,
  Download,
  Copy,
  RefreshCw,
  Sparkles,
  User,
  Briefcase,
  Eye,
  Edit,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface CoverLetterData {
  content: string;
  style: string;
  word_count: number;
  processing_time: number;
  status: string;
}

export const CoverLetter: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [resumeData, setResumeData] = useState<any>(null);
  const [jobDescription, setJobDescription] = useState("");
  const [userName, setUserName] = useState("");
  const [coverLetter, setCoverLetter] = useState<CoverLetterData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [isEditing, setIsEditing] = useState(false);
  const [editedContent, setEditedContent] = useState("");

  /**
   * Load resume data on component mount
   */
  useEffect(() => {
    const loadResumeData = async () => {
      if (!id) return;
      
      try {
        setIsLoading(true);
        const data = await getResumeById(Number(id));
        setResumeData(data);
        
        // Pre-fill user name if available
        if (data.metadata?.name) {
          setUserName(data.metadata.name);
        }
        
        if (!data.parsed) {
          setError("Resume must be parsed before generating cover letters. Please upload a valid resume.");
        }
      } catch (error: any) {
        setError(error.message || "Failed to load resume data");
        toast({
          title: "Failed to load resume",
          description: error.message,
          variant: "destructive",
        });
      } finally {
        setIsLoading(false);
      }
    };

    loadResumeData();
  }, [id]);

  /**
   * Generate cover letter
   */
  const handleGenerateCoverLetter = async () => {
    if (!id || !jobDescription.trim()) {
      toast({
        title: "Missing information",
        description: "Please provide a job description to generate a tailored cover letter.",
        variant: "destructive",
      });
      return;
    }

    try {
      setIsGenerating(true);
      setProgress(0);
      setError(null);

      // Simulate progress for better UX
      const progressInterval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 12;
        });
      }, 1500);

      const data = await createCoverLetter(Number(id), jobDescription, userName);
      
      clearInterval(progressInterval);
      setProgress(100);
      
      setTimeout(() => {
        setCoverLetter(data);
        setEditedContent(data.content);
        setProgress(0);
        
        toast({
          title: "Cover letter generated successfully!",
          description: `Generated ${data.word_count} words in ${data.processing_time?.toFixed(1) || 0}s`,
        });
      }, 500);

    } catch (error: any) {
      setProgress(0);
      setError(error.message || "Failed to generate cover letter");
      toast({
        title: "Failed to generate cover letter",
        description: error.message || "There was an error generating your cover letter. Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsGenerating(false);
    }
  };

  /**
   * Copy cover letter to clipboard
   */
  const handleCopy = async () => {
    const contentToCopy = isEditing ? editedContent : coverLetter?.content;
    if (!contentToCopy) return;

    try {
      await navigator.clipboard.writeText(contentToCopy);
      toast({
        title: "Copied to clipboard",
        description: "Cover letter has been copied to your clipboard.",
      });
    } catch (error) {
      toast({
        title: "Failed to copy",
        description: "Unable to copy to clipboard. Please select and copy manually.",
        variant: "destructive",
      });
    }
  };

  /**
   * Save edited content
   */
  const handleSaveEdit = () => {
    if (coverLetter) {
      setCoverLetter({
        ...coverLetter,
        content: editedContent,
        word_count: editedContent.split(/\s+/).length,
      });
    }
    setIsEditing(false);
    toast({
      title: "Changes saved",
      description: "Your cover letter edits have been saved.",
    });
  };

  /**
   * Cancel editing
   */
  const handleCancelEdit = () => {
    setEditedContent(coverLetter?.content || "");
    setIsEditing(false);
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="container max-w-4xl mx-auto py-8 px-4">
        <div className="space-y-6">
          <div className="flex items-center gap-2">
            <Skeleton className="h-6 w-6" />
            <Skeleton className="h-6 w-32" />
          </div>
          <Skeleton className="h-8 w-64" />
          <div className="grid gap-6 md:grid-cols-2">
            {[1, 2].map((i) => (
              <Card key={i}>
                <CardHeader>
                  <Skeleton className="h-6 w-32" />
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <Skeleton className="h-4 w-full" />
                    <Skeleton className="h-32 w-full" />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container max-w-4xl mx-auto py-8 px-4">
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" onClick={() => navigate(`/resume/${id}`)}>
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back to Resume
            </Button>
            <div>
              <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
                <FileText className="h-8 w-8 text-purple-600" />
                Cover Letter Generator
              </h1>
              <p className="text-muted-foreground">
                Create tailored cover letters using AI for specific job applications
              </p>
            </div>
          </div>
          
          {coverLetter && (
            <div className="flex gap-2">
              <Button variant="outline" onClick={handleCopy}>
                <Copy className="h-4 w-4 mr-2" />
                Copy
              </Button>
              <Button variant="outline" disabled>
                <Download className="h-4 w-4 mr-2" />
                Export
              </Button>
            </div>
          )}
        </div>

        {/* Resume Info */}
        {resumeData && (
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-full bg-purple-100 flex items-center justify-center">
                    <FileText className="h-5 w-5 text-purple-600" />
                  </div>
                  <div>
                    <p className="font-medium">{resumeData.filename}</p>
                    <p className="text-sm text-muted-foreground">
                      {resumeData.metadata?.name || "Resume for cover letter"}
                    </p>
                  </div>
                </div>
                <Badge variant={resumeData.parsed ? "default" : "destructive"}>
                  {resumeData.parsed ? "Ready for Cover Letter" : "Parsing Required"}
                </Badge>
              </div>
            </CardContent>
          </Card>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Input Section */}
          <div className="space-y-6">
            {/* User Information */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <User className="h-5 w-5" />
                  Personal Information
                </CardTitle>
                <CardDescription>
                  Your name will be used to personalize the cover letter
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  <Label htmlFor="userName">Full Name</Label>
                  <Input
                    id="userName"
                    placeholder="Enter your full name"
                    value={userName}
                    onChange={(e) => setUserName(e.target.value)}
                  />
                </div>
              </CardContent>
            </Card>

            {/* Job Description Input */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Briefcase className="h-5 w-5" />
                  Job Description
                </CardTitle>
                <CardDescription>
                  Paste the complete job description to generate a tailored cover letter
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="jobDescription">Job Description</Label>
                  <Textarea
                    id="jobDescription"
                    placeholder="Paste the job description here..."
                    value={jobDescription}
                    onChange={(e) => setJobDescription(e.target.value)}
                    rows={12}
                    className="resize-none"
                  />
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>{jobDescription.length} characters</span>
                    <span>{jobDescription.split(/\s+/).filter(word => word.length > 0).length} words</span>
                  </div>
                </div>

                {!resumeData?.parsed ? (
                  <div className="text-center py-4">
                    <AlertCircle className="h-8 w-8 text-destructive mx-auto mb-2" />
                    <p className="text-sm text-muted-foreground">
                      Resume must be parsed before generating cover letters
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {isGenerating && (
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span>Generating cover letter...</span>
                          <span>{progress}%</span>
                        </div>
                        <Progress value={progress} className="w-full" />
                        <p className="text-xs text-muted-foreground text-center">
                          AI is crafting a personalized cover letter for you
                        </p>
                      </div>
                    )}
                    
                    <Button
                      onClick={handleGenerateCoverLetter}
                      disabled={isGenerating || !resumeData?.parsed || !jobDescription.trim()}
                      className="w-full"
                      size="lg"
                    >
                      {isGenerating ? (
                        <>
                          <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                          Generating Cover Letter...
                        </>
                      ) : (
                        <>
                          <Sparkles className="h-4 w-4 mr-2" />
                          Generate Cover Letter
                        </>
                      )}
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Output Section */}
          <div className="space-y-6">
            {/* Error State */}
            {error && (
              <Card>
                <CardContent className="py-8">
                  <div className="text-center space-y-4">
                    <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
                    <div className="space-y-2">
                      <h3 className="text-lg font-semibold">Failed to Generate Cover Letter</h3>
                      <p className="text-muted-foreground">{error}</p>
                    </div>
                    <Button onClick={handleGenerateCoverLetter} variant="outline">
                      <RefreshCw className="h-4 w-4 mr-2" />
                      Try Again
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Cover Letter Output */}
            {coverLetter && (
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center gap-2">
                        <FileText className="h-5 w-5" />
                        Generated Cover Letter
                      </CardTitle>
                      <CardDescription>
                        AI-generated and tailored to the job description
                      </CardDescription>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setIsEditing(!isEditing)}
                      >
                        {isEditing ? (
                          <>
                            <Eye className="h-4 w-4 mr-2" />
                            Preview
                          </>
                        ) : (
                          <>
                            <Edit className="h-4 w-4 mr-2" />
                            Edit
                          </>
                        )}
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Statistics */}
                  <div className="flex gap-4 text-sm text-muted-foreground">
                    <span>Words: {coverLetter.word_count}</span>
                    <span>Style: {coverLetter.style || "Professional"}</span>
                    {coverLetter.processing_time && (
                      <span>Generated in: {coverLetter.processing_time.toFixed(1)}s</span>
                    )}
                  </div>

                  {/* Content */}
                  <div className="border rounded-lg p-4 bg-background">
                    {isEditing ? (
                      <div className="space-y-4">
                        <Textarea
                          value={editedContent}
                          onChange={(e) => setEditedContent(e.target.value)}
                          rows={20}
                          className="resize-none text-sm"
                        />
                        <div className="flex gap-2">
                          <Button onClick={handleSaveEdit} size="sm">
                            Save Changes
                          </Button>
                          <Button onClick={handleCancelEdit} variant="outline" size="sm">
                            Cancel
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <div className="prose prose-sm max-w-none">
                        <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
                          {coverLetter.content}
                        </pre>
                      </div>
                    )}
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2">
                    <Button onClick={handleCopy} variant="outline" className="flex-1">
                      <Copy className="h-4 w-4 mr-2" />
                      Copy to Clipboard
                    </Button>
                    <Button variant="outline" className="flex-1" disabled>
                      <Download className="h-4 w-4 mr-2" />
                      Download PDF
                    </Button>
                  </div>

                  {/* Regenerate */}
                  <Button
                    onClick={handleGenerateCoverLetter}
                    variant="outline"
                    className="w-full"
                    disabled={isGenerating}
                  >
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Generate New Version
                  </Button>
                </CardContent>
              </Card>
            )}

            {/* Placeholder */}
            {!coverLetter && !error && !isGenerating && (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center space-y-4">
                    <div className="h-12 w-12 rounded-full bg-muted flex items-center justify-center mx-auto">
                      <FileText className="h-6 w-6 text-muted-foreground" />
                    </div>
                    <div className="space-y-2">
                      <h3 className="text-lg font-semibold">Ready to Generate</h3>
                      <p className="text-muted-foreground">
                        Provide a job description and click generate to create your personalized cover letter
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>

        {/* Next Steps */}
        {coverLetter && (
          <Card>
            <CardHeader>
              <CardTitle>Next Steps</CardTitle>
              <CardDescription>
                Continue your job application process
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-3 md:grid-cols-2">
                <Button
                  variant="outline"
                  onClick={() => navigate(`/resume/${id}/insights`)}
                  className="justify-start"
                >
                  <Sparkles className="h-4 w-4 mr-2" />
                  View Resume Insights
                </Button>
                <Button
                  variant="outline"
                  onClick={() => navigate(`/resume/${id}/job-matches`)}
                  className="justify-start"
                >
                  <Briefcase className="h-4 w-4 mr-2" />
                  Find Job Matches
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}; 