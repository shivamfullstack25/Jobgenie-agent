/**
 * Resume Insights Page for JobGenie.
 * 
 * Displays AI-generated insights including strengths, weaknesses, recommendations,
 * and skill gap analysis with comprehensive error handling and loading states.
 */

import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { generateInsights, getResumeById } from "@/api/resumeApi";
import { toast } from "@/components/ui/use-toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import {
  AlertCircle,
  ArrowLeft,
  Brain,
  CheckCircle,
  TrendingUp,
  Target,
  Users,
  Lightbulb,
  RefreshCw,
  Download,
  Share,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface InsightItem {
  category: string;
  items: string[];
  icon: React.ReactNode;
  color: string;
}

interface InsightsData {
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
  suggested_roles: string[];
  skill_gaps: string[];
  overall_score: number;
  processing_time: number;
  status: string;
}

export const ResumeInsights: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [insights, setInsights] = useState<InsightsData | null>(null);
  const [resumeData, setResumeData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);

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
        
        if (!data.parsed) {
          setError("Resume must be parsed before generating insights. Please upload a valid resume.");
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
   * Generate AI insights
   */
  const handleGenerateInsights = async () => {
    if (!id) return;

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
          return prev + 15;
        });
      }, 1000);

      const data = await generateInsights(Number(id));
      
      clearInterval(progressInterval);
      setProgress(100);
      
      setTimeout(() => {
        setInsights(data);
        setProgress(0);
        
        toast({
          title: "Insights generated successfully!",
          description: "Your AI-powered resume analysis is ready.",
        });
      }, 500);

    } catch (error: any) {
      setProgress(0);
      setError(error.message || "Failed to generate insights");
      toast({
        title: "Failed to generate insights",
        description: error.message || "There was an error analyzing your resume. Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsGenerating(false);
    }
  };

  /**
   * Get insight sections for display
   */
  const getInsightSections = (): InsightItem[] => {
    if (!insights) return [];

    return [
      {
        category: "Strengths",
        items: insights.strengths || [],
        icon: <TrendingUp className="h-5 w-5" />,
        color: "text-green-600 bg-green-50 border-green-200",
      },
      {
        category: "Areas for Improvement",
        items: insights.weaknesses || [],
        icon: <Target className="h-5 w-5" />,
        color: "text-orange-600 bg-orange-50 border-orange-200",
      },
      {
        category: "Recommendations",
        items: insights.recommendations || [],
        icon: <Lightbulb className="h-5 w-5" />,
        color: "text-blue-600 bg-blue-50 border-blue-200",
      },
      {
        category: "Suggested Roles",
        items: insights.suggested_roles || [],
        icon: <Users className="h-5 w-5" />,
        color: "text-purple-600 bg-purple-50 border-purple-200",
      },
      {
        category: "Skill Gaps",
        items: insights.skill_gaps || [],
        icon: <AlertCircle className="h-5 w-5" />,
        color: "text-red-600 bg-red-50 border-red-200",
      },
    ].filter(section => section.items.length > 0);
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="container max-w-4xl mx-auto py-8 px-4">
        <div className="space-y-6">
          <div className="flex items-center gap-2">
            <Skeleton className="h-6 w-6" />
            <Skeleton className="h-6 w-24" />
          </div>
          <Skeleton className="h-8 w-64" />
          <div className="grid gap-6">
            {[1, 2, 3].map((i) => (
              <Card key={i}>
                <CardHeader>
                  <Skeleton className="h-6 w-32" />
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <Skeleton className="h-4 w-full" />
                    <Skeleton className="h-4 w-3/4" />
                    <Skeleton className="h-4 w-1/2" />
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
                <Brain className="h-8 w-8 text-blue-600" />
                AI Insights
              </h1>
              <p className="text-muted-foreground">
                AI-powered analysis of your resume with personalized recommendations
              </p>
            </div>
          </div>
          
          {insights && (
            <div className="flex gap-2">
              <Button variant="outline" disabled>
                <Download className="h-4 w-4 mr-2" />
                Export
              </Button>
              <Button variant="outline" disabled>
                <Share className="h-4 w-4 mr-2" />
                Share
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
                  <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                    <Brain className="h-5 w-5 text-blue-600" />
                  </div>
                  <div>
                    <p className="font-medium">{resumeData.filename}</p>
                    <p className="text-sm text-muted-foreground">
                      {resumeData.metadata?.name || "Resume analysis"}
                    </p>
                  </div>
                </div>
                <Badge variant={resumeData.parsed ? "default" : "destructive"}>
                  {resumeData.parsed ? "Ready for Analysis" : "Parsing Required"}
                </Badge>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Generate Insights Section */}
        {!insights && !error && (
          <Card>
            <CardHeader>
              <CardTitle>Generate AI Insights</CardTitle>
              <CardDescription>
                Get personalized recommendations, identify strengths, and discover improvement opportunities
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {!resumeData?.parsed ? (
                <div className="text-center py-8">
                  <AlertCircle className="h-12 w-12 text-destructive mx-auto mb-4" />
                  <h3 className="text-lg font-semibold mb-2">Resume Not Parsed</h3>
                  <p className="text-muted-foreground mb-4">
                    Your resume needs to be successfully parsed before we can generate insights.
                  </p>
                  <Button onClick={() => navigate(`/resume/${id}`)} variant="outline">
                    Back to Resume
                  </Button>
                </div>
              ) : (
                <div className="space-y-4">
                  {isGenerating && (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Analyzing resume...</span>
                        <span>{progress}%</span>
                      </div>
                      <Progress value={progress} className="w-full" />
                      <p className="text-xs text-muted-foreground text-center">
                        This may take 30-60 seconds while our AI analyzes your resume
                      </p>
                    </div>
                  )}
                  
                  <Button
                    onClick={handleGenerateInsights}
                    disabled={isGenerating || !resumeData?.parsed}
                    className="w-full"
                    size="lg"
                  >
                    {isGenerating ? (
                      <>
                        <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                        Generating Insights...
                      </>
                    ) : (
                      <>
                        <Brain className="h-4 w-4 mr-2" />
                        Generate AI Insights
                      </>
                    )}
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Error State */}
        {error && (
          <Card>
            <CardContent className="py-8">
              <div className="text-center space-y-4">
                <AlertCircle className="h-12 w-12 text-destructive mx-auto" />
                <div className="space-y-2">
                  <h3 className="text-lg font-semibold">Failed to Generate Insights</h3>
                  <p className="text-muted-foreground">{error}</p>
                </div>
                <Button onClick={handleGenerateInsights} variant="outline">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Try Again
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Insights Results */}
        {insights && (
          <div className="space-y-6">
            {/* Overall Score */}
            {insights.overall_score && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CheckCircle className="h-5 w-5 text-green-600" />
                    Overall Resume Score
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center gap-4">
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium">Resume Quality</span>
                        <span className="text-sm text-muted-foreground">
                          {insights.overall_score}/10
                        </span>
                      </div>
                      <Progress value={insights.overall_score * 10} className="w-full" />
                    </div>
                    <div className="text-center">
                      <div className="text-3xl font-bold text-blue-600">
                        {insights.overall_score.toFixed(1)}
                      </div>
                      <div className="text-sm text-muted-foreground">out of 10</div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Insight Sections */}
            <div className="grid gap-6">
              {getInsightSections().map((section, index) => (
                <Card key={index} className={cn("border-l-4", section.color)}>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <div className={cn("p-2 rounded-full", section.color)}>
                        {section.icon}
                      </div>
                      {section.category}
                      <Badge variant="outline">{section.items.length}</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="space-y-2">
                      {section.items.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <div className="h-1.5 w-1.5 rounded-full bg-current mt-2 flex-shrink-0" />
                          <span className="text-sm">{item}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* Processing Info */}
            {insights.processing_time && (
              <Card>
                <CardContent className="pt-6">
                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>Analysis completed in {insights.processing_time.toFixed(1)} seconds</span>
                    <span>Generated by JobGenie AI</span>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Next Steps */}
            <Card>
              <CardHeader>
                <CardTitle>Next Steps</CardTitle>
                <CardDescription>
                  Continue improving your resume and job search
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid gap-3 md:grid-cols-2">
                  <Button
                    variant="outline"
                    onClick={() => navigate(`/resume/${id}/job-matches`)}
                    className="justify-start"
                  >
                    <Users className="h-4 w-4 mr-2" />
                    Find Job Matches
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => navigate(`/resume/${id}/cover-letter`)}
                    className="justify-start"
                  >
                    <Target className="h-4 w-4 mr-2" />
                    Generate Cover Letter
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}; 