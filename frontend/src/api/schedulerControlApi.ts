/**
 * Scheduler Control API Client for JobGenie Frontend.
 * 
 * Provides comprehensive scheduler control functionality including:
 * - Start/pause/resume scheduler operations
 * - Status monitoring and tracking
 * - Manual job search triggers
 * - Session history and analytics
 * - Real-time status updates
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for scheduler control
export interface SchedulerStatus {
  active: boolean;
  status: "active" | "paused" | "disabled" | "error" | "maintenance";
  message: string;
  next_run_at?: string;
}

export interface SchedulerControlResponse {
  message: string;
  active: boolean;
  status: string;
}

export interface SchedulerSession {
  id: string;
  user_id: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  session_type: string;
  started_at: string;
  completed_at?: string;
  duration_seconds?: number;
  job_results: {
    total_found: number;
    after_filtering: number;
    attempted: number;
    successful: number;
    failed: number;
    skipped: number;
    success_rate: number;
  };
  metrics: {
    average_match_score?: number;
    top_match_score?: number;
    companies_applied: string[];
    job_types_applied: string[];
  };
  platform_stats: Record<string, any>;
  search_parameters: Record<string, any>;
  error_info: {
    error_message?: string;
    error_details?: Record<string, any>;
  };
  task_id?: string;
}

export interface SchedulerSessionsResponse {
  sessions: SchedulerSession[];
  total_count: number;
  page_size: number;
  offset: number;
  has_more: boolean;
}

export interface ManualRunResponse {
  message: string;
  session_id: string;
  task_id: string;
  max_applications: number;
  status: string;
}

export interface AdminSchedulerInfo {
  user_id: string;
  email: string;
  username: string;
  status: string;
  enabled: boolean;
  paused_by_user: boolean;
  next_run_at?: string;
  last_run_at?: string;
  total_runs: number;
  success_rate: number;
  total_applications: number;
  last_error?: string;
  is_user_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface AdminSchedulersResponse {
  schedulers: AdminSchedulerInfo[];
  total_count: number;
  active_count: number;
  paused_count: number;
  error_count: number;
}

// =============================================================================
// SCHEDULER CONTROL FUNCTIONS
// =============================================================================

/**
 * Start the scheduler for the current user.
 * 
 * @returns Promise containing control response
 */
export const startScheduler = async (): Promise<SchedulerControlResponse> => {
  try {
    const response: AxiosResponse<SchedulerControlResponse> = await axiosInstance.post(
      "/scheduler/start"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Scheduler is already running or cannot be started.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.status === 500) {
      throw new Error("Failed to start scheduler. Please check your settings and try again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to start scheduler. Please try again.");
    }
  }
};

/**
 * Pause the scheduler for the current user.
 * 
 * @returns Promise containing control response
 */
export const pauseScheduler = async (): Promise<SchedulerControlResponse> => {
  try {
    const response: AxiosResponse<SchedulerControlResponse> = await axiosInstance.post(
      "/scheduler/pause"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Scheduler not found. Please start the scheduler first.");
    } else if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Scheduler cannot be paused in its current state.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to pause scheduler. Please try again.");
    }
  }
};

/**
 * Resume a paused scheduler for the current user.
 * 
 * @returns Promise containing control response
 */
export const resumeScheduler = async (): Promise<SchedulerControlResponse> => {
  try {
    const response: AxiosResponse<SchedulerControlResponse> = await axiosInstance.post(
      "/scheduler/resume"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Scheduler not found. Please start the scheduler first.");
    } else if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Scheduler is not in a paused state.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to resume scheduler. Please try again.");
    }
  }
};

/**
 * Get the current scheduler status for the user.
 * 
 * @returns Promise containing scheduler status
 */
export const getSchedulerStatus = async (): Promise<SchedulerStatus> => {
  try {
    const response: AxiosResponse<SchedulerStatus> = await axiosInstance.get(
      "/scheduler/status"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get scheduler status. Please try again.");
    }
  }
};

/**
 * Trigger a manual scheduler run immediately.
 * 
 * @param maxApplications - Maximum number of applications to submit (1-50)
 * @returns Promise containing manual run response
 */
export const runSchedulerNow = async (maxApplications: number = 25): Promise<ManualRunResponse> => {
  try {
    const response: AxiosResponse<ManualRunResponse> = await axiosInstance.post(
      `/scheduler/run-now?max_applications=${maxApplications}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Scheduler not configured. Please start the scheduler first.");
    } else if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Cannot run scheduler in its current state.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to start manual job search. Please try again.");
    }
  }
};

/**
 * Get scheduler sessions history for the current user.
 * 
 * @param limit - Number of sessions to return (1-100)
 * @param offset - Number of sessions to skip
 * @returns Promise containing sessions list
 */
export const getSchedulerSessions = async (
  limit: number = 20,
  offset: number = 0
): Promise<SchedulerSessionsResponse> => {
  try {
    const params = new URLSearchParams();
    params.append("limit", limit.toString());
    params.append("offset", offset.toString());
    
    const response: AxiosResponse<SchedulerSessionsResponse> = await axiosInstance.get(
      `/scheduler/sessions?${params.toString()}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get scheduler sessions. Please try again.");
    }
  }
};

/**
 * Get all user schedulers (admin only).
 * 
 * @returns Promise containing admin schedulers response
 */
export const getAdminSchedulers = async (): Promise<AdminSchedulersResponse> => {
  try {
    const response: AxiosResponse<AdminSchedulersResponse> = await axiosInstance.get(
      "/scheduler/admin/users"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get admin scheduler data. Please try again.");
    }
  }
};

// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

/**
 * Get status color for UI display.
 * 
 * @param status - Scheduler status
 * @returns Color class or hex code
 */
export const getSchedulerStatusColor = (status: string): string => {
  const colors: Record<string, string> = {
    "active": "#10b981",      // green
    "paused": "#f59e0b",      // amber
    "disabled": "#6b7280",    // gray
    "error": "#ef4444",       // red
    "maintenance": "#8b5cf6"  // purple
  };
  
  return colors[status] || "#6b7280";
};

/**
 * Get status display name.
 * 
 * @param status - Scheduler status
 * @returns Human-readable status name
 */
export const getSchedulerStatusDisplayName = (status: string): string => {
  const names: Record<string, string> = {
    "active": "Active",
    "paused": "Paused",
    "disabled": "Disabled",
    "error": "Error",
    "maintenance": "Maintenance"
  };
  
  return names[status] || status.charAt(0).toUpperCase() + status.slice(1);
};

/**
 * Get session status color for UI display.
 * 
 * @param status - Session status
 * @returns Color class or hex code
 */
export const getSessionStatusColor = (status: string): string => {
  const colors: Record<string, string> = {
    "pending": "#f59e0b",     // amber
    "running": "#3b82f6",     // blue
    "completed": "#10b981",   // green
    "failed": "#ef4444",      // red
    "cancelled": "#6b7280"    // gray
  };
  
  return colors[status] || "#6b7280";
};

/**
 * Format duration for display.
 * 
 * @param seconds - Duration in seconds
 * @returns Formatted duration string
 */
export const formatDuration = (seconds?: number): string => {
  if (!seconds) return "N/A";
  
  if (seconds < 60) {
    return `${Math.round(seconds)}s`;
  } else if (seconds < 3600) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.round(seconds % 60);
    return `${minutes}m ${remainingSeconds}s`;
  } else {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${hours}h ${minutes}m`;
  }
};

/**
 * Format next run time for display.
 * 
 * @param nextRunAt - Next run timestamp
 * @returns Formatted time string
 */
export const formatNextRun = (nextRunAt?: string): string => {
  if (!nextRunAt) return "Not scheduled";
  
  const nextRun = new Date(nextRunAt);
  const now = new Date();
  const diff = nextRun.getTime() - now.getTime();
  
  if (diff < 0) {
    return "Overdue";
  } else if (diff < 60 * 60 * 1000) {
    // Less than 1 hour
    const minutes = Math.floor(diff / (60 * 1000));
    return `In ${minutes} minute${minutes !== 1 ? 's' : ''}`;
  } else if (diff < 24 * 60 * 60 * 1000) {
    // Less than 1 day
    const hours = Math.floor(diff / (60 * 60 * 1000));
    return `In ${hours} hour${hours !== 1 ? 's' : ''}`;
  } else {
    // More than 1 day
    const days = Math.floor(diff / (24 * 60 * 60 * 1000));
    return `In ${days} day${days !== 1 ? 's' : ''}`;
  }
};

/**
 * Calculate success rate percentage.
 * 
 * @param successful - Number of successful items
 * @param total - Total number of items
 * @returns Success rate as percentage string
 */
export const calculateSuccessRate = (successful: number, total: number): string => {
  if (total === 0) return "0%";
  return `${Math.round((successful / total) * 100)}%`;
};

/**
 * Validate max applications input.
 * 
 * @param value - Max applications value
 * @returns Validation result
 */
export const validateMaxApplications = (value: number): { valid: boolean; error?: string } => {
  if (!Number.isInteger(value)) {
    return { valid: false, error: "Must be a whole number" };
  }
  
  if (value < 1) {
    return { valid: false, error: "Must be at least 1" };
  }
  
  if (value > 50) {
    return { valid: false, error: "Cannot exceed 50 applications per run" };
  }
  
  return { valid: true };
};

/**
 * Check if scheduler can be started.
 * 
 * @param status - Current scheduler status
 * @returns Whether scheduler can be started
 */
export const canStartScheduler = (status: SchedulerStatus): boolean => {
  return !status.active && ["disabled", "paused", "error"].includes(status.status);
};

/**
 * Check if scheduler can be paused.
 * 
 * @param status - Current scheduler status
 * @returns Whether scheduler can be paused
 */
export const canPauseScheduler = (status: SchedulerStatus): boolean => {
  return status.active && status.status === "active";
};

/**
 * Check if scheduler can be resumed.
 * 
 * @param status - Current scheduler status
 * @returns Whether scheduler can be resumed
 */
export const canResumeScheduler = (status: SchedulerStatus): boolean => {
  return !status.active && status.status === "paused";
};

/**
 * Check if manual run can be triggered.
 * 
 * @param status - Current scheduler status
 * @returns Whether manual run can be triggered
 */
export const canRunManually = (status: SchedulerStatus): boolean => {
  return ["active", "paused"].includes(status.status);
};

// Export all functions and types
export type {
  SchedulerStatus,
  SchedulerControlResponse,
  SchedulerSession,
  SchedulerSessionsResponse,
  ManualRunResponse,
  AdminSchedulerInfo,
  AdminSchedulersResponse
};

// Export main functions
export {
  startScheduler,
  pauseScheduler,
  resumeScheduler,
  getSchedulerStatus,
  runSchedulerNow,
  getSchedulerSessions,
  getAdminSchedulers,
  getSchedulerStatusColor,
  getSchedulerStatusDisplayName,
  getSessionStatusColor,
  formatDuration,
  formatNextRun,
  calculateSuccessRate,
  validateMaxApplications,
  canStartScheduler,
  canPauseScheduler,
  canResumeScheduler,
  canRunManually
}; 