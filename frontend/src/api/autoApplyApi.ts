/**
 * Auto-Apply API Client for JobGenie Frontend.
 * 
 * Provides comprehensive API client for automated job applications including
 * session management, progress tracking, real-time updates, and error handling.
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for auto-apply functionality
export enum JobPlatform {
  LINKEDIN = "linkedin",
  INDEED = "indeed",
  GLASSDOOR = "glassdoor",
  MONSTER = "monster",
  ZIPRECRUITER = "ziprecruiter",
  GENERIC = "generic"
}

export enum ApplicationStatus {
  PENDING = "pending",
  IN_PROGRESS = "in_progress",
  APPLIED = "applied",
  FAILED = "failed",
  SKIPPED = "skipped",
  BLOCKED = "blocked"
}

export interface JobApplicationRequest {
  id?: string;
  title: string;
  company: string;
  location: string;
  url: string;
  description: string;
  platform: JobPlatform;
  salary_range?: string;
  job_type?: string;
  experience_level?: string;
  remote_friendly?: boolean;
  custom_cover_letter?: string;
}

export interface CredentialsRequest {
  email: string;
  password: string;
  platform_specific?: Record<string, string>;
}

export interface AutoApplySettings {
  max_applications_per_session?: number;
  delay_between_applications?: number;
  skip_already_applied?: boolean;
  generate_custom_cover_letters?: boolean;
  apply_to_similar_jobs?: boolean;
  preferred_job_types?: string[];
  salary_range?: {
    min: number;
    max: number;
  };
  location_preferences?: string[];
  experience_level_filter?: string[];
}

export interface AutoApplyRequest {
  jobs: JobApplicationRequest[];
  credentials: CredentialsRequest;
  settings?: AutoApplySettings;
}

export interface ApplicationResult {
  job_id: string;
  job_title: string;
  company: string;
  job_url: string;
  platform: JobPlatform;
  status: ApplicationStatus;
  applied_at?: string;
  error_message?: string;
  application_id?: string;
  time_taken?: number;
}

export interface SessionStatus {
  session_id: string;
  user_id: string;
  status: string;
  started_at: string;
  completed_at?: string;
  job_count: number;
  completed_count: number;
  successful_count: number;
  failed_count: number;
  skipped_count: number;
  results: ApplicationResult[];
}

export interface SessionSummary {
  total_sessions: number;
  active_sessions: number;
  total_applications: number;
  successful_applications: number;
  failed_applications: number;
  average_success_rate: number;
  last_session_date?: string;
}

export interface AutoApplyProgress {
  session_id: string;
  current_job: string;
  progress_percentage: number;
  completed_count: number;
  total_count: number;
  current_status: string;
  estimated_time_remaining?: number;
}

// Rate limit information
export interface RateLimitInfo {
  hourly_limit: number;
  daily_limit: number;
  session_limit: number;
  current_hourly_usage: number;
  current_daily_usage: number;
  reset_time_hourly: string;
  reset_time_daily: string;
}

/**
 * Start a new auto-apply session.
 * 
 * @param request - The auto-apply request with jobs, credentials, and settings
 * @returns Promise containing the initial session status
 */
export const startAutoApplySession = async (request: AutoApplyRequest): Promise<SessionStatus> => {
  try {
    // Validate request before sending
    validateAutoApplyRequest(request);
    
    const response: AxiosResponse<SessionStatus> = await axiosInstance.post(
      "/auto-apply/start",
      request
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid auto-apply request");
    } else if (error.response?.status === 429) {
      throw new Error(error.response.data.detail || "Rate limit exceeded. Please try again later.");
    } else if (error.response?.status === 403) {
      throw new Error("You don't have permission to use auto-apply. Please check your account status.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to start auto-apply session. Please try again.");
    }
  }
};

/**
 * Get all user's auto-apply sessions.
 * 
 * @param limit - Maximum number of sessions to return
 * @param offset - Number of sessions to skip
 * @returns Promise containing array of session statuses
 */
export const getUserSessions = async (
  limit: number = 10,
  offset: number = 0
): Promise<SessionStatus[]> => {
  try {
    const response: AxiosResponse<SessionStatus[]> = await axiosInstance.get(
      `/auto-apply/sessions?limit=${limit}&offset=${offset}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Access denied. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch sessions. Please try again.");
    }
  }
};

/**
 * Get status of a specific auto-apply session.
 * 
 * @param sessionId - ID of the session to check
 * @returns Promise containing detailed session status
 */
export const getSessionStatus = async (sessionId: string): Promise<SessionStatus> => {
  try {
    const response: AxiosResponse<SessionStatus> = await axiosInstance.get(
      `/auto-apply/sessions/${sessionId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Session not found. It may have expired or been deleted.");
    } else if (error.response?.status === 403) {
      throw new Error("Access denied. You can only view your own sessions.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch session status. Please try again.");
    }
  }
};

/**
 * Stop a running auto-apply session.
 * 
 * @param sessionId - ID of the session to stop
 * @returns Promise indicating success
 */
export const stopSession = async (sessionId: string): Promise<void> => {
  try {
    await axiosInstance.post(`/auto-apply/sessions/${sessionId}/stop`);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Session not found or already completed.");
    } else if (error.response?.status === 403) {
      throw new Error("Access denied. You can only stop your own sessions.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to stop session. Please try again.");
    }
  }
};

/**
 * Get user's auto-apply summary statistics.
 * 
 * @returns Promise containing summary statistics
 */
export const getUserSummary = async (): Promise<SessionSummary> => {
  try {
    const response: AxiosResponse<SessionSummary> = await axiosInstance.get(
      "/auto-apply/summary"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Access denied. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch summary. Please try again.");
    }
  }
};

/**
 * Get current rate limit information.
 * 
 * @returns Promise containing rate limit information
 */
export const getRateLimitInfo = async (): Promise<RateLimitInfo> => {
  try {
    const response: AxiosResponse<RateLimitInfo> = await axiosInstance.get(
      "/auto-apply/rate-limits"
    );
    
    return response.data;
  } catch (error: any) {
    // Return default values if endpoint doesn't exist yet
    return {
      hourly_limit: 100,
      daily_limit: 500,
      session_limit: 50,
      current_hourly_usage: 0,
      current_daily_usage: 0,
      reset_time_hourly: new Date(Date.now() + 3600000).toISOString(),
      reset_time_daily: new Date(Date.now() + 86400000).toISOString()
    };
  }
};

/**
 * Validate job URLs and extract platform information.
 * 
 * @param urls - Array of job URLs to validate
 * @returns Promise containing validated job information
 */
export const validateJobUrls = async (urls: string[]): Promise<{
  valid_jobs: Array<{
    url: string;
    platform: JobPlatform;
    title?: string;
    company?: string;
  }>;
  invalid_urls: string[];
}> => {
  try {
    const response = await axiosInstance.post("/auto-apply/validate-urls", {
      urls
    });
    
    return response.data;
  } catch (error: any) {
    // Fallback validation if endpoint doesn't exist
    return validateJobUrlsClient(urls);
  }
};

/**
 * Get auto-apply statistics and analytics.
 * 
 * @param period - Time period for statistics (7d, 30d, 90d)
 * @returns Promise containing analytics data
 */
export const getAutoApplyAnalytics = async (period: string = "30d"): Promise<{
  applications_over_time: Array<{ date: string; count: number; success_rate: number }>;
  platform_breakdown: Array<{ platform: JobPlatform; count: number; success_rate: number }>;
  job_type_breakdown: Array<{ job_type: string; count: number; success_rate: number }>;
  success_factors: {
    best_times: string[];
    successful_platforms: JobPlatform[];
    optimal_batch_size: number;
  };
}> => {
  try {
    const response = await axiosInstance.get(
      `/auto-apply/analytics?period=${period}`
    );
    
    return response.data;
  } catch (error: any) {
    // Return empty analytics if endpoint doesn't exist
    return {
      applications_over_time: [],
      platform_breakdown: [],
      job_type_breakdown: [],
      success_factors: {
        best_times: [],
        successful_platforms: [],
        optimal_batch_size: 10
      }
    };
  }
};

// Utility functions

/**
 * Client-side validation of auto-apply request.
 * 
 * @param request - Auto-apply request to validate
 * @throws Error if request is invalid
 */
export const validateAutoApplyRequest = (request: AutoApplyRequest): void => {
  // Validate jobs
  if (!request.jobs || request.jobs.length === 0) {
    throw new Error("At least one job is required");
  }
  
  if (request.jobs.length > 50) {
    throw new Error("Cannot apply to more than 50 jobs in a single session");
  }
  
  // Validate credentials
  if (!request.credentials.email || !request.credentials.password) {
    throw new Error("Email and password are required");
  }
  
  if (!isValidEmail(request.credentials.email)) {
    throw new Error("Invalid email format");
  }
  
  // Validate job URLs
  for (const job of request.jobs) {
    if (!job.url || !isValidUrl(job.url)) {
      throw new Error(`Invalid job URL: ${job.url}`);
    }
    
    if (!job.title || job.title.trim().length === 0) {
      throw new Error("Job title is required");
    }
    
    if (!job.company || job.company.trim().length === 0) {
      throw new Error("Company name is required");
    }
  }
};

/**
 * Client-side job URL validation and platform detection.
 * 
 * @param urls - Array of URLs to validate
 * @returns Validation results
 */
export const validateJobUrlsClient = (urls: string[]): {
  valid_jobs: Array<{
    url: string;
    platform: JobPlatform;
    title?: string;
    company?: string;
  }>;
  invalid_urls: string[];
} => {
  const valid_jobs: Array<{
    url: string;
    platform: JobPlatform;
    title?: string;
    company?: string;
  }> = [];
  const invalid_urls: string[] = [];
  
  for (const url of urls) {
    if (!isValidUrl(url)) {
      invalid_urls.push(url);
      continue;
    }
    
    const platform = detectJobPlatform(url);
    valid_jobs.push({
      url,
      platform
    });
  }
  
  return { valid_jobs, invalid_urls };
};

/**
 * Detect job platform from URL.
 * 
 * @param url - Job URL
 * @returns Detected platform
 */
export const detectJobPlatform = (url: string): JobPlatform => {
  const urlLower = url.toLowerCase();
  
  if (urlLower.includes('linkedin.com')) return JobPlatform.LINKEDIN;
  if (urlLower.includes('indeed.com')) return JobPlatform.INDEED;
  if (urlLower.includes('glassdoor.com')) return JobPlatform.GLASSDOOR;
  if (urlLower.includes('monster.com')) return JobPlatform.MONSTER;
  if (urlLower.includes('ziprecruiter.com')) return JobPlatform.ZIPRECRUITER;
  
  return JobPlatform.GENERIC;
};

/**
 * Extract job information from URL (best effort).
 * 
 * @param url - Job URL
 * @returns Extracted job information
 */
export const extractJobInfoFromUrl = (url: string): {
  title?: string;
  company?: string;
  location?: string;
} => {
  // Basic extraction - in production, use backend service
  try {
    const urlObj = new URL(url);
    const params = new URLSearchParams(urlObj.search);
    
    // LinkedIn
    if (url.includes('linkedin.com')) {
      return {
        title: params.get('title') || undefined,
        company: params.get('company') || undefined,
        location: params.get('location') || undefined
      };
    }
    
    // Indeed
    if (url.includes('indeed.com')) {
      return {
        title: params.get('q') || undefined,
        location: params.get('l') || undefined
      };
    }
    
    return {};
  } catch {
    return {};
  }
};

/**
 * Calculate estimated completion time for auto-apply session.
 * 
 * @param jobCount - Number of jobs to apply to
 * @param settings - Auto-apply settings
 * @returns Estimated completion time in minutes
 */
export const estimateCompletionTime = (
  jobCount: number,
  settings?: AutoApplySettings
): number => {
  const baseTimePerJob = 45; // seconds
  const delayBetweenApplications = settings?.delay_between_applications || 30;
  
  const totalTime = (jobCount * (baseTimePerJob + delayBetweenApplications)) / 60;
  return Math.ceil(totalTime);
};

/**
 * Format session status for display.
 * 
 * @param status - Session status
 * @returns Formatted status string
 */
export const formatSessionStatus = (status: string): string => {
  const statusMap: Record<string, string> = {
    'starting': 'Starting...',
    'running': 'In Progress',
    'completed': 'Completed',
    'failed': 'Failed',
    'stopped': 'Stopped',
    'paused': 'Paused'
  };
  
  return statusMap[status] || status;
};

/**
 * Calculate success rate for session.
 * 
 * @param session - Session status
 * @returns Success rate as percentage
 */
export const calculateSuccessRate = (session: SessionStatus): number => {
  if (session.completed_count === 0) return 0;
  return Math.round((session.successful_count / session.completed_count) * 100);
};

/**
 * Get status color for display.
 * 
 * @param status - Application or session status
 * @returns CSS color class
 */
export const getStatusColor = (status: string): string => {
  const colorMap: Record<string, string> = {
    'applied': 'text-green-600',
    'completed': 'text-green-600',
    'running': 'text-blue-600',
    'failed': 'text-red-600',
    'stopped': 'text-orange-600',
    'skipped': 'text-yellow-600',
    'pending': 'text-gray-600'
  };
  
  return colorMap[status] || 'text-gray-600';
};

// Validation helper functions
const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

const isValidUrl = (url: string): boolean => {
  try {
    new URL(url);
    return url.startsWith('http://') || url.startsWith('https://');
  } catch {
    return false;
  }
};

// Export types for external use
export type {
  JobApplicationRequest,
  CredentialsRequest,
  AutoApplySettings,
  AutoApplyRequest,
  ApplicationResult,
  SessionStatus,
  SessionSummary,
  AutoApplyProgress,
  RateLimitInfo
}; 