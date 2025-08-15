/**
 * Job Matches Page for JobGenie.
 * 
 * Displays real-time job matches from multiple platforms with AI-powered ranking,
 * advanced filtering, and comprehensive job details with application tracking.
 */

import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { findJobMatches, getResumeById } from "@/api/resumeApi";
import { toast, jobgenieToast } from "@/components/ui/use-toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { LoadingSpinner, InlineLoadingSpinner, CardLoadingSkeleton } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  AlertCircle,
  ArrowLeft,
  Search,
  MapPin,
  Building,
  DollarSign,
  Clock,
  ExternalLink,
  Star,
  RefreshCw,
  Filter,
  TrendingUp,
  Users,
  Globe,
  Briefcase,
  CheckCircle,
  XCircle,
  Clock3,
  Send,
  Eye,
  Heart,
  BookmarkPlus,
  Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";

// Application status enum
export enum ApplicationStatus {
  NOT_APPLIED = "not_applied",
  APPLIED = "applied", 
  FAILED = "failed",
  IN_PROGRESS = "in_progress",
  VIEWED = "viewed",
  SAVED = "saved",
  REJECTED = "rejected",
  INTERVIEW = "interview"
}

interface JobMatch {
  id?: string;
  title: string;
  company: string;
  location: string;
  description: string;
  salary_range?: string;
  job_type?: string;
  remote?: boolean;
  url: string;
  source: string;
  posted_date?: string;
  compatibility_score: number;
  application_status?: ApplicationStatus;
  applied_at?: string;
  ai_insights?: {
    match_reasons: string[];
    skill_alignment: number;
    experience_match: number;
  };
}

interface JobMatchesData {
  jobs: JobMatch[];
  total_matches: number;
  sources_searched: string[];
  processing_time: number;
  status: string;
  search_parameters: Record<string, any>;
}

interface SearchPreferences {
  role: string;
  location: string;
  experience: string;
  salary_range: string;
  job_type: string;
  remote: boolean;
  country: string;
  include_linkedin: boolean;
  include_naukri: boolean;
  include_indeed: boolean;
}

/**
 * Get status badge styling based on application status.
 */
const getStatusBadge = (status: ApplicationStatus) => {
  const badgeStyles = {
    [ApplicationStatus.NOT_APPLIED]: {
      className: "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300",
      icon: <Clock3 className="h-3 w-3" />,
      label: "Not Applied"
    },
    [ApplicationStatus.APPLIED]: {
      className: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300",
      icon: <CheckCircle className="h-3 w-3" />,
      label: "Applied"
    },
    [ApplicationStatus.FAILED]: {
      className: "bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300",
      icon: <XCircle className="h-3 w-3" />,
      label: "Failed"
    },
    [ApplicationStatus.IN_PROGRESS]: {
      className: "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300",
      icon: <RefreshCw className="h-3 w-3 animate-spin" />,
      label: "Applying"
    },
    [ApplicationStatus.VIEWED]: {
      className: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300",
      icon: <Eye className="h-3 w-3" />,
      label: "Viewed"
    },
    [ApplicationStatus.SAVED]: {
      className: "bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300",
      icon: <BookmarkPlus className="h-3 w-3" />,
      label: "Saved"
    },
    [ApplicationStatus.REJECTED]: {
      className: "bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300",
      icon: <XCircle className="h-3 w-3" />,
      label: "Rejected"
    },
    [ApplicationStatus.INTERVIEW]: {
      className: "bg-emerald-100 text-emerald-700 dark:bg-emerald-900 dark:text-emerald-300",
      icon: <Zap className="h-3 w-3" />,
      label: "Interview"
    }
  };

  return badgeStyles[status] || badgeStyles[ApplicationStatus.NOT_APPLIED];
};

/**
 * Get source badge styling.
 */
const getSourceBadge = (source: string) => {
  const sourceStyles: Record<string, string> = {
    linkedin: "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300",
    indeed: "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300",
    naukri: "bg-purple-100 text-purple-700 dark:bg-purple-900 dark:text-purple-300",
    glassdoor: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300",
    monster: "bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300",
  };
  return sourceStyles[source.toLowerCase()] || "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300";
};

/**
 * Get compatibility score color styling.
 */
const getScoreColor = (score: number) => {
  if (score >= 8) return "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300";
  if (score >= 6) return "bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300";
  return "bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300";
};

/**
 * Format posted date for display.
 */
const formatPostedDate = (dateString?: string) => {
  if (!dateString) return "Recently";
  
  try {
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now.getTime() - date.getTime());
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 1) return "1 day ago";
    if (diffDays < 7) return `${diffDays} days ago`;
    if (diffDays < 30) return `${Math.ceil(diffDays / 7)} weeks ago`;
    return date.toLocaleDateString();
  } catch {
    return "Recently";
  }
};

export const JobMatches: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [resumeData, setResumeData] = useState<any>(null);
  const [jobMatches, setJobMatches] = useState<JobMatchesData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [showFilters, setShowFilters] = useState(false);
  
  const [preferences, setPreferences] = useState<SearchPreferences>({
    role: "",
    location: "",
    experience: "",
    salary_range: "",
    job_type: "",
    remote: false,
    country: "US",
    include_linkedin: true,
    include_naukri: false,
    include_indeed: true
  });

  // Load resume data on mount
  useEffect(() => {
    const loadResumeData = async () => {
      if (!id) {
        navigate("/");
        return;
      }

      try {
        setIsLoading(true);
        const data = await getResumeById(id);
        setResumeData(data);
        
        // Set initial preferences from resume data
        if (data?.parsed?.personal_info) {
          setPreferences(prev => ({
            ...prev,
            role: data.parsed.personal_info.title || data.parsed.work_experience?.[0]?.title || "",
            location: data.parsed.personal_info.location || "",
          }));
        }
        
      } catch (error: any) {
        setError(error.message);
        toast.error("Failed to load resume data", {
          description: error.message,
        });
      } finally {
        setIsLoading(false);
      }
    };

    loadResumeData();
  }, [id, navigate]);

  // Job search handler with enhanced progress tracking
  const handleJobSearch = async () => {
    if (!resumeData?.parsed) {
      toast.warning("Resume not parsed", {
        description: "Please wait for resume parsing to complete before searching for jobs.",
      });
      return;
    }

    setIsSearching(true);
    setError(null);
    setProgress(0);

    // Simulate progress updates
    const progressInterval = setInterval(() => {
      setProgress(prev => {
        if (prev >= 90) return prev;
        return prev + Math.random() * 15;
      });
    }, 500);

    try {
      const searchParams = {
        ...preferences,
        resume_text: resumeData.full_text,
        skills: resumeData.parsed.skills || [],
        experience_years: resumeData.parsed.experience_years || 0
      };

      const results = await findJobMatches(id!, searchParams);
      
      // Add mock application status to jobs (in production, this would come from the backend)
      const jobsWithStatus = results.jobs.map((job: JobMatch) => ({
        ...job,
        id: job.id || `job_${Date.now()}_${Math.random()}`,
        application_status: ApplicationStatus.NOT_APPLIED
      }));

      setJobMatches({
        ...results,
        jobs: jobsWithStatus
      });
      
      setProgress(100);
      
      jobgenieToast.success(`Found ${results.total_matches} job matches!`, {
        description: `Searched ${results.sources_searched?.length || 1} job platforms in ${results.processing_time?.toFixed(1) || 0}s`,
      });
      
    } catch (error: any) {
      setError(error.message);
      toast.error("Job search failed", {
        description: error.message,
      });
    } finally {
      clearInterval(progressInterval);
      setIsSearching(false);
      setProgress(0);
    }
  };

  // Mock function to handle job application
  const handleApplyToJob = async (job: JobMatch) => {
    try {
      // Update job status to in progress
      setJobMatches(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          jobs: prev.jobs.map(j => 
            j.id === job.id 
              ? { ...j, application_status: ApplicationStatus.IN_PROGRESS }
              : j
          )
        };
      });

      // Simulate API call delay
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      // Randomly succeed or fail for demo
      const success = Math.random() > 0.2; // 80% success rate
      
      setJobMatches(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          jobs: prev.jobs.map(j => 
            j.id === job.id 
              ? { 
                  ...j, 
                  application_status: success ? ApplicationStatus.APPLIED : ApplicationStatus.FAILED,
                  applied_at: success ? new Date().toISOString() : undefined
                }
              : j
          )
        };
      });

      if (success) {
        jobgenieToast.jobApplied(job.title, job.company);
      } else {
        toast.error("Application failed", {
          description: `Failed to apply to ${job.title} at ${job.company}. Please try again.`,
        });
      }
      
    } catch (error: any) {
      toast.error("Application error", {
        description: error.message,
      });
      
      // Reset status on error
      setJobMatches(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          jobs: prev.jobs.map(j => 
            j.id === job.id 
              ? { ...j, application_status: ApplicationStatus.NOT_APPLIED }
              : j
          )
        };
      });
    }
  };

  // Loading state
  if (isLoading) {
    return (
      <PageWrapper loading={true} loadingMessage="Loading resume data..." />
    );
  }

  return (
    <PageWrapper>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 py-8">
        <div className="container max-w-7xl mx-auto px-4">
          {/* Header */}
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-4">
              <Button variant="ghost" size="sm" onClick={() => navigate(-1)}>
                <ArrowLeft className="h-4 w-4 mr-2" />
                Back
              </Button>
              <div>
                <h1 className="text-3xl font-bold tracking-tight">Job Matches</h1>
                <p className="text-muted-foreground">
                  AI-powered job recommendations based on your resume
                </p>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowFilters(!showFilters)}
              className="lg:hidden"
            >
              <Filter className="h-4 w-4 mr-2" />
              Filters
            </Button>
          </div>

          {/* Main Content Grid */}
          <div className="grid gap-6 lg:grid-cols-4">
            {/* Filters Sidebar */}
            <div className={cn(
              "lg:col-span-1 space-y-6",
              showFilters ? "block" : "hidden lg:block"
            )}>
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Search className="h-5 w-5" />
                    Search Preferences
                  </CardTitle>
                  <CardDescription>
                    Customize your job search criteria
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Role Input */}
                  <div className="space-y-2">
                    <Label htmlFor="role">Job Role</Label>
                    <Input
                      id="role"
                      placeholder="e.g., Software Engineer"
                      value={preferences.role}
                      onChange={(e) => setPreferences({...preferences, role: e.target.value})}
                    />
                  </div>

                  {/* Location Input */}
                  <div className="space-y-2">
                    <Label htmlFor="location">Location</Label>
                    <Input
                      id="location"
                      placeholder="e.g., San Francisco, CA"
                      value={preferences.location}
                      onChange={(e) => setPreferences({...preferences, location: e.target.value})}
                    />
                  </div>

                  {/* Experience Level */}
                  <div className="space-y-2">
                    <Label htmlFor="experience">Experience Level</Label>
                    <Input
                      id="experience"
                      placeholder="e.g., 2-4 years"
                      value={preferences.experience}
                      onChange={(e) => setPreferences({...preferences, experience: e.target.value})}
                    />
                  </div>

                  {/* Salary Range */}
                  <div className="space-y-2">
                    <Label htmlFor="salary">Salary Range</Label>
                    <Input
                      id="salary"
                      placeholder="e.g., $80,000 - $120,000"
                      value={preferences.salary_range}
                      onChange={(e) => setPreferences({...preferences, salary_range: e.target.value})}
                    />
                  </div>

                  {/* Remote Work */}
                  <div className="flex items-center space-x-2">
                    <Checkbox
                      id="remote"
                      checked={preferences.remote}
                      onCheckedChange={(checked) => 
                        setPreferences({...preferences, remote: checked as boolean})
                      }
                    />
                    <Label htmlFor="remote">Remote work</Label>
                  </div>

                  <Separator />

                  {/* Source Selection */}
                  <div className="space-y-3">
                    <Label>Job Sources</Label>
                    <div className="space-y-2">
                      <div className="flex items-center space-x-2">
                        <Checkbox
                          id="linkedin"
                          checked={preferences.include_linkedin}
                          onCheckedChange={(checked) => 
                            setPreferences({...preferences, include_linkedin: checked as boolean})
                          }
                        />
                        <Label htmlFor="linkedin">LinkedIn</Label>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Checkbox
                          id="indeed"
                          checked={preferences.include_indeed}
                          onCheckedChange={(checked) => 
                            setPreferences({...preferences, include_indeed: checked as boolean})
                          }
                        />
                        <Label htmlFor="indeed">Indeed</Label>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Checkbox
                          id="naukri"
                          checked={preferences.include_naukri}
                          onCheckedChange={(checked) => 
                            setPreferences({...preferences, include_naukri: checked as boolean})
                          }
                        />
                        <Label htmlFor="naukri">Naukri</Label>
                      </div>
                    </div>
                  </div>

                  {!resumeData?.parsed ? (
                    <div className="text-center py-4">
                      <AlertCircle className="h-8 w-8 text-destructive mx-auto mb-2" />
                      <p className="text-sm text-muted-foreground">
                        Resume must be parsed before job matching
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {isSearching && (
                        <div className="space-y-2">
                          <div className="flex items-center justify-between text-sm">
                            <span>Searching jobs...</span>
                            <span>{Math.round(progress)}%</span>
                          </div>
                          <Progress value={progress} className="w-full" />
                          <p className="text-xs text-muted-foreground text-center animate-pulse">
                            Searching multiple job platforms
                          </p>
                        </div>
                      )}
                      
                      <Button
                        onClick={handleJobSearch}
                        disabled={isSearching || !resumeData?.parsed}
                        className="w-full"
                        size="lg"
                      >
                        {isSearching ? (
                          <InlineLoadingSpinner message="Searching Jobs..." />
                        ) : (
                          <>
                            <Search className="h-4 w-4 mr-2" />
                            Find Job Matches
                          </>
                        )}
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Job Results */}
            <div className="lg:col-span-3 space-y-6">
              {/* Error State */}
              {error && (
                <Card>
                  <CardContent className="py-8">
                    <div className="text-center space-y-4">
                      <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
                      <div className="space-y-2">
                        <h3 className="text-lg font-semibold">Failed to Find Job Matches</h3>
                        <p className="text-muted-foreground">{error}</p>
                      </div>
                      <Button onClick={handleJobSearch} variant="outline">
                        <RefreshCw className="h-4 w-4 mr-2" />
                        Try Again
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Job Results Header */}
              {jobMatches && (
                <Card>
                  <CardHeader>
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                      <div>
                        <CardTitle className="flex items-center gap-2">
                          <TrendingUp className="h-5 w-5" />
                          Found {jobMatches.total_matches} Job Matches
                        </CardTitle>
                        <CardDescription>
                          Ranked by AI compatibility with your resume
                        </CardDescription>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {jobMatches.sources_searched?.map((source) => (
                          <Badge key={source} className={getSourceBadge(source)}>
                            {source}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between text-sm text-muted-foreground gap-2">
                      <span>
                        Search completed in {jobMatches.processing_time?.toFixed(1) || 0} seconds
                      </span>
                      <span>Sorted by compatibility score</span>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Job List */}
              {jobMatches?.jobs && (
                <div className="space-y-4">
                  {jobMatches.jobs.map((job, index) => {
                    const statusBadge = getStatusBadge(job.application_status || ApplicationStatus.NOT_APPLIED);
                    
                    return (
                      <Card key={job.id || index} className="hover:shadow-md transition-all duration-200 border-l-4 border-l-transparent hover:border-l-blue-500">
                        <CardHeader>
                          <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
                            <div className="flex-1 space-y-3">
                              <div className="flex flex-wrap items-center gap-2">
                                <h3 className="font-semibold text-lg leading-tight">{job.title}</h3>
                                <Badge className={cn("text-xs", getScoreColor(job.compatibility_score))}>
                                  <Star className="h-3 w-3 mr-1" />
                                  {job.compatibility_score}/10
                                </Badge>
                                <Badge className={cn("text-xs flex items-center gap-1", statusBadge.className)}>
                                  {statusBadge.icon}
                                  {statusBadge.label}
                                </Badge>
                              </div>
                              
                              <div className="flex flex-wrap items-center gap-3 sm:gap-4 text-sm text-muted-foreground">
                                <div className="flex items-center gap-1">
                                  <Building className="h-4 w-4" />
                                  <span className="font-medium">{job.company}</span>
                                </div>
                                <div className="flex items-center gap-1">
                                  <MapPin className="h-4 w-4" />
                                  {job.location}
                                  {job.remote && <Badge variant="outline" className="ml-1 text-xs">Remote</Badge>}
                                </div>
                                <div className="flex items-center gap-1">
                                  <Clock className="h-4 w-4" />
                                  {formatPostedDate(job.posted_date)}
                                </div>
                              </div>
                              
                              {job.salary_range && (
                                <div className="flex items-center gap-1 text-sm text-green-600 dark:text-green-400">
                                  <DollarSign className="h-4 w-4" />
                                  {job.salary_range}
                                </div>
                              )}
                            </div>
                            
                            <div className="flex flex-col sm:flex-row lg:flex-col items-start sm:items-center lg:items-end gap-2">
                              <Badge className={getSourceBadge(job.source)}>
                                {job.source}
                              </Badge>
                              <div className="flex gap-2">
                                <Button size="sm" variant="outline" asChild>
                                  <a href={job.url} target="_blank" rel="noopener noreferrer">
                                    <ExternalLink className="h-4 w-4 mr-2" />
                                    View
                                  </a>
                                </Button>
                                <Button 
                                  size="sm" 
                                  onClick={() => handleApplyToJob(job)}
                                  disabled={job.application_status === ApplicationStatus.IN_PROGRESS || job.application_status === ApplicationStatus.APPLIED}
                                >
                                  {job.application_status === ApplicationStatus.IN_PROGRESS ? (
                                    <InlineLoadingSpinner size="sm" />
                                  ) : job.application_status === ApplicationStatus.APPLIED ? (
                                    <>
                                      <CheckCircle className="h-4 w-4 mr-2" />
                                      Applied
                                    </>
                                  ) : (
                                    <>
                                      <Send className="h-4 w-4 mr-2" />
                                      Apply
                                    </>
                                  )}
                                </Button>
                              </div>
                            </div>
                          </div>
                        </CardHeader>
                        <CardContent className="pt-0">
                          <p className="text-sm text-muted-foreground mb-4 line-clamp-3">
                            {job.description}
                          </p>
                          
                          {job.ai_insights && (
                            <div className="border-t pt-4 space-y-3">
                              <h4 className="font-medium text-sm mb-2 flex items-center gap-2">
                                <Zap className="h-4 w-4 text-blue-500" />
                                AI Match Analysis:
                              </h4>
                              <div className="grid gap-3 sm:grid-cols-2">
                                <div className="space-y-1">
                                  <div className="text-xs text-muted-foreground">Skill Alignment</div>
                                  <div className="flex items-center gap-2">
                                    <Progress value={job.ai_insights.skill_alignment * 10} className="h-2 flex-1" />
                                    <span className="text-xs font-medium">{job.ai_insights.skill_alignment}/10</span>
                                  </div>
                                </div>
                                <div className="space-y-1">
                                  <div className="text-xs text-muted-foreground">Experience Match</div>
                                  <div className="flex items-center gap-2">
                                    <Progress value={job.ai_insights.experience_match * 10} className="h-2 flex-1" />
                                    <span className="text-xs font-medium">{job.ai_insights.experience_match}/10</span>
                                  </div>
                                </div>
                              </div>
                              {job.ai_insights.match_reasons?.length > 0 && (
                                <div className="space-y-1">
                                  <div className="text-xs text-muted-foreground">Match Reasons:</div>
                                  <ul className="text-xs text-muted-foreground space-y-1">
                                    {job.ai_insights.match_reasons.slice(0, 3).map((reason, i) => (
                                      <li key={i} className="flex items-start gap-1">
                                        <span className="text-blue-500 mt-1">•</span>
                                        {reason}
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>
                          )}
                          
                          {job.applied_at && (
                            <div className="border-t pt-3 mt-3">
                              <div className="text-xs text-muted-foreground">
                                Applied on {new Date(job.applied_at).toLocaleDateString()}
                              </div>
                            </div>
                          )}
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              )}

              {/* Empty State */}
              {!jobMatches && !error && !isSearching && (
                <Card>
                  <CardContent className="py-12">
                    <div className="text-center space-y-4">
                      <div className="mx-auto h-24 w-24 text-muted-foreground">
                        <Briefcase className="h-full w-full" />
                      </div>
                      <div className="space-y-2">
                        <h3 className="text-lg font-semibold">Ready to Find Your Dream Job?</h3>
                        <p className="text-muted-foreground max-w-md mx-auto">
                          Use the search panel to find job opportunities that match your skills and experience.
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Loading State for Job Search */}
              {isSearching && (
                <div className="space-y-4">
                  {Array.from({ length: 3 }, (_, i) => (
                    <CardLoadingSkeleton key={i} />
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}; 