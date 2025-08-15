/**
 * Scheduler API Client for JobGenie Frontend.
 * 
 * Provides comprehensive API client for autonomous scheduler functionality including
 * preferences management, session control, insights generation, and task monitoring.
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for scheduler functionality
export interface SchedulerPreferences {
  auto_scheduler_enabled: boolean;
  preferred_search_hour: number; // 0-23 UTC
  search_days: number[]; // 0=Sunday, 6=Saturday
  max_daily_applications: number; // 1-50
  job_keywords: string[];
  preferred_locations: string[];
  preferred_job_types: string[];
  experience_levels: string[];
  salary_range?: {
    min: number;
    max: number;
  };
  remote_only: boolean;
  excluded_companies: string[];
  platform_credentials: Record<string, string>;
}

export interface SchedulerStatus {
  enabled: boolean;
  next_run?: string;
  last_run?: string;
  total_jobs_found: number;
  total_applications: number;
  success_rate: number;
  preferences?: SchedulerPreferences;
}

export interface SessionInfo {
  session_id: string;
  user_id: string;
  started_at: string;
  completed_at?: string;
  status: string;
  jobs_found: number;
  jobs_applied: number;
  jobs_failed: number;
  jobs_skipped: number;
  success_rate: number;
  error_message?: string;
}

export interface SchedulerInsights {
  user_id: string;
  period_days: number;
  total_applications: number;
  successful_applications: number;
  success_rate: number;
  top_companies: [string, number][];
  top_platforms: [string, number][];
  recommendations: string[];
  timestamp: string;
}

export interface TaskStatus {
  task_id: string;
  status: string;
  result?: any;
  traceback?: string;
  date_done?: string;
}

export interface AdminSchedulerOverview {
  total_users: number;
  active_schedulers: number;
  total_scheduled_tasks: number;
  system_tasks: number;
  scheduler_status: string;
  daily_applications: number;
  success_rate: number;
  top_performing_users: Array<{
    user_id: string;
    total_applications: number;
    successful_applications: number;
    success_rate: number;
  }>;
  recent_errors: Array<{
    error: string;
    timestamp: string;
    user_id?: string;
  }>;
}

export interface UserSchedulerInfo {
  user_id: string;
  email: string;
  full_name: string;
  schedule: string;
  max_applications: number;
  next_run?: string;
  is_active: boolean;
}

/**
 * Enable the auto-scheduler with specified preferences.
 * 
 * @param preferences - Scheduler preferences and settings
 * @returns Promise containing the scheduler status
 */
export const enableScheduler = async (preferences: SchedulerPreferences): Promise<SchedulerStatus> => {
  try {
    const response: AxiosResponse<SchedulerStatus> = await axiosInstance.post(
      "/scheduler/enable",
      preferences
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid scheduler preferences");
    } else if (error.response?.status === 403) {
      throw new Error("Account must be active and have a resume uploaded to use scheduler");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to enable scheduler. Please try again.");
    }
  }
};

/**
 * Disable the auto-scheduler for the current user.
 * 
 * @returns Promise indicating success
 */
export const disableScheduler = async (): Promise<void> => {
  try {
    await axiosInstance.post("/scheduler/disable");
  } catch (error: any) {
    if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to disable scheduler. Please try again.");
    }
  }
};

/**
 * Update scheduler preferences.
 * 
 * @param preferences - Updated scheduler preferences
 * @returns Promise containing the updated scheduler status
 */
export const updateSchedulerPreferences = async (preferences: SchedulerPreferences): Promise<SchedulerStatus> => {
  try {
    const response: AxiosResponse<SchedulerStatus> = await axiosInstance.put(
      "/scheduler/preferences",
      preferences
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid scheduler preferences");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update scheduler preferences. Please try again.");
    }
  }
};

/**
 * Get current scheduler status for the user.
 * 
 * @returns Promise containing the scheduler status
 */
export const getSchedulerStatus = async (): Promise<SchedulerStatus> => {
  try {
    const response: AxiosResponse<SchedulerStatus> = await axiosInstance.get(
      "/scheduler/status"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Access denied. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get scheduler status. Please try again.");
    }
  }
};

/**
 * Trigger an immediate scheduler run.
 * 
 * @param maxApplications - Maximum number of applications to submit
 * @returns Promise containing task information
 */
export const runSchedulerNow = async (maxApplications: number = 25): Promise<{
  message: string;
  task_id: string;
  max_applications: number;
}> => {
  try {
    const response = await axiosInstance.post(
      `/scheduler/run-now?max_applications=${maxApplications}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Scheduler must be enabled to run manually");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to start scheduler run. Please try again.");
    }
  }
};

/**
 * Get user's scheduler session history.
 * 
 * @param limit - Maximum number of sessions to return
 * @param offset - Number of sessions to skip
 * @returns Promise containing array of session info
 */
export const getUserSessions = async (
  limit: number = 10,
  offset: number = 0
): Promise<SessionInfo[]> => {
  try {
    const response: AxiosResponse<SessionInfo[]> = await axiosInstance.get(
      `/scheduler/sessions?limit=${limit}&offset=${offset}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Access denied. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch session history. Please try again.");
    }
  }
};

/**
 * Get personalized insights for the user's scheduler activity.
 * 
 * @param periodDays - Number of days to analyze (7-365)
 * @returns Promise containing scheduler insights
 */
export const getUserInsights = async (periodDays: number = 30): Promise<SchedulerInsights> => {
  try {
    const response: AxiosResponse<SchedulerInsights> = await axiosInstance.get(
      `/scheduler/insights?period_days=${periodDays}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error(`No application data found for the last ${periodDays} days`);
    } else if (error.response?.status === 403) {
      throw new Error("Access denied. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to generate insights. Please try again.");
    }
  }
};

/**
 * Get status of a specific task.
 * 
 * @param taskId - ID of the task to check
 * @returns Promise containing task status
 */
export const getTaskStatus = async (taskId: string): Promise<TaskStatus> => {
  try {
    const response: AxiosResponse<TaskStatus> = await axiosInstance.get(
      `/scheduler/tasks/${taskId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Task not found or has expired");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get task status. Please try again.");
    }
  }
};

/**
 * Cancel a running task.
 * 
 * @param taskId - ID of the task to cancel
 * @returns Promise indicating success
 */
export const cancelTask = async (taskId: string): Promise<void> => {
  try {
    await axiosInstance.post(`/scheduler/tasks/${taskId}/cancel`);
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error("Failed to cancel task. It may have already completed.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to cancel task. Please try again.");
    }
  }
};

// Admin API functions

/**
 * Get comprehensive scheduler overview for administrators.
 * 
 * @returns Promise containing admin scheduler overview
 */
export const getAdminSchedulerOverview = async (): Promise<AdminSchedulerOverview> => {
  try {
    const response: AxiosResponse<AdminSchedulerOverview> = await axiosInstance.get(
      "/scheduler/admin/overview"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get scheduler overview. Please try again.");
    }
  }
};

/**
 * Get all user schedulers for administrative monitoring.
 * 
 * @returns Promise containing array of user scheduler info
 */
export const getAllUserSchedulers = async (): Promise<UserSchedulerInfo[]> => {
  try {
    const response: AxiosResponse<UserSchedulerInfo[]> = await axiosInstance.get(
      "/scheduler/admin/users"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get user schedulers. Please try again.");
    }
  }
};

/**
 * Run a health check on the scheduler system.
 * 
 * @returns Promise containing task information
 */
export const runHealthCheck = async (): Promise<{
  message: string;
  task_id: string;
}> => {
  try {
    const response = await axiosInstance.post("/scheduler/admin/health-check");
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to start health check. Please try again.");
    }
  }
};

// Utility functions

/**
 * Format scheduler preferences for display.
 * 
 * @param preferences - Scheduler preferences
 * @returns Formatted preferences object
 */
export const formatSchedulerPreferences = (preferences: SchedulerPreferences): {
  searchTime: string;
  searchDays: string;
  maxApplications: string;
  keywords: string;
  locations: string;
} => {
  const formatHour = (hour: number): string => {
    const date = new Date();
    date.setHours(hour, 0, 0, 0);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZoneName: 'short' });
  };
  
  const formatDays = (days: number[]): string => {
    const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    return days.map(day => dayNames[day]).join(', ');
  };
  
  return {
    searchTime: formatHour(preferences.preferred_search_hour),
    searchDays: formatDays(preferences.search_days),
    maxApplications: `${preferences.max_daily_applications} per day`,
    keywords: preferences.job_keywords.join(', ') || 'Any',
    locations: preferences.preferred_locations.join(', ') || 'Any'
  };
};

/**
 * Calculate next run time based on preferences.
 * 
 * @param preferences - Scheduler preferences
 * @returns Next run time as Date object
 */
export const calculateNextRun = (preferences: SchedulerPreferences): Date => {
  const now = new Date();
  const currentWeekday = now.getDay(); // 0=Sunday
  const searchHour = preferences.preferred_search_hour;
  const searchDays = preferences.search_days;
  
  // Find next scheduled day
  let nextDay = null;
  for (const day of searchDays.sort()) {
    if (day > currentWeekday || (day === currentWeekday && now.getHours() < searchHour)) {
      nextDay = day;
      break;
    }
  }
  
  if (nextDay === null) {
    // Next run is next week
    nextDay = Math.min(...searchDays);
  }
  
  const daysUntilNext = nextDay > currentWeekday 
    ? nextDay - currentWeekday 
    : (7 - currentWeekday) + nextDay;
  
  const nextRun = new Date(now);
  nextRun.setDate(now.getDate() + daysUntilNext);
  nextRun.setHours(searchHour, 0, 0, 0);
  
  return nextRun;
};

/**
 * Validate scheduler preferences.
 * 
 * @param preferences - Preferences to validate
 * @returns Validation result with errors if any
 */
export const validateSchedulerPreferences = (preferences: Partial<SchedulerPreferences>): {
  valid: boolean;
  errors: string[];
} => {
  const errors: string[] = [];
  
  // Check required fields
  if (preferences.preferred_search_hour === undefined) {
    errors.push("Search hour is required");
  } else if (preferences.preferred_search_hour < 0 || preferences.preferred_search_hour > 23) {
    errors.push("Search hour must be between 0 and 23");
  }
  
  if (!preferences.search_days || preferences.search_days.length === 0) {
    errors.push("At least one search day must be selected");
  } else if (preferences.search_days.some(day => day < 0 || day > 6)) {
    errors.push("Search days must be between 0 (Sunday) and 6 (Saturday)");
  }
  
  if (preferences.max_daily_applications === undefined) {
    errors.push("Maximum daily applications is required");
  } else if (preferences.max_daily_applications < 1 || preferences.max_daily_applications > 50) {
    errors.push("Maximum daily applications must be between 1 and 50");
  }
  
  // Check array limits
  if (preferences.job_keywords && preferences.job_keywords.length > 20) {
    errors.push("Maximum 20 job keywords allowed");
  }
  
  if (preferences.preferred_locations && preferences.preferred_locations.length > 10) {
    errors.push("Maximum 10 preferred locations allowed");
  }
  
  if (preferences.excluded_companies && preferences.excluded_companies.length > 50) {
    errors.push("Maximum 50 excluded companies allowed");
  }
  
  return {
    valid: errors.length === 0,
    errors
  };
};

/**
 * Get default scheduler preferences.
 * 
 * @returns Default preferences object
 */
export const getDefaultSchedulerPreferences = (): SchedulerPreferences => ({
  auto_scheduler_enabled: false,
  preferred_search_hour: 6, // 6 AM UTC
  search_days: [1, 2, 3, 4, 5], // Monday to Friday
  max_daily_applications: 25,
  job_keywords: [],
  preferred_locations: [],
  preferred_job_types: [],
  experience_levels: [],
  remote_only: false,
  excluded_companies: [],
  platform_credentials: {}
});

/**
 * Format session info for display.
 * 
 * @param session - Session information
 * @returns Formatted session data
 */
export const formatSessionInfo = (session: SessionInfo): {
  duration: string;
  efficiency: string;
  status: string;
  summary: string;
} => {
  const startTime = new Date(session.started_at);
  const endTime = session.completed_at ? new Date(session.completed_at) : new Date();
  const duration = Math.round((endTime.getTime() - startTime.getTime()) / (1000 * 60)); // minutes
  
  const efficiency = session.jobs_found > 0 
    ? `${Math.round((session.jobs_applied / session.jobs_found) * 100)}%`
    : '0%';
  
  const summary = `Applied to ${session.jobs_applied} out of ${session.jobs_found} jobs found`;
  
  return {
    duration: `${duration} minutes`,
    efficiency,
    status: session.status.charAt(0).toUpperCase() + session.status.slice(1),
    summary
  };
};

/**
 * Get status color for display.
 * 
 * @param status - Session or task status
 * @returns CSS color class
 */
export const getStatusColor = (status: string): string => {
  const colorMap: Record<string, string> = {
    'completed': 'text-green-600',
    'running': 'text-blue-600',
    'pending': 'text-yellow-600',
    'failed': 'text-red-600',
    'cancelled': 'text-gray-600',
    'success': 'text-green-600',
    'failure': 'text-red-600'
  };
  
  return colorMap[status.toLowerCase()] || 'text-gray-600';
};

/**
 * Poll task status until completion.
 * 
 * @param taskId - Task ID to poll
 * @param onUpdate - Callback for status updates
 * @param maxPolls - Maximum number of polls before giving up
 * @returns Promise that resolves when task completes
 */
export const pollTaskStatus = async (
  taskId: string,
  onUpdate?: (status: TaskStatus) => void,
  maxPolls: number = 60
): Promise<TaskStatus> => {
  for (let i = 0; i < maxPolls; i++) {
    try {
      const status = await getTaskStatus(taskId);
      
      if (onUpdate) {
        onUpdate(status);
      }
      
      if (['SUCCESS', 'FAILURE', 'REVOKED'].includes(status.status)) {
        return status;
      }
      
      // Wait 2 seconds before next poll
      await new Promise(resolve => setTimeout(resolve, 2000));
      
    } catch (error) {
      console.error(`Failed to poll task ${taskId}:`, error);
      break;
    }
  }
  
  throw new Error(`Task ${taskId} polling timed out`);
};

// Export types for external use
export type {
  SchedulerPreferences,
  SchedulerStatus,
  SessionInfo,
  SchedulerInsights,
  TaskStatus,
  AdminSchedulerOverview,
  UserSchedulerInfo
}; 