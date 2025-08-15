/**
 * Activity Logs API Client for JobGenie Frontend.
 * 
 * Provides comprehensive activity logs functionality including:
 * - Fetching user activity logs with filtering and pagination
 * - Activity statistics and analytics
 * - Activity type management
 * - Real-time activity tracking
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for activity logs
export interface ActivityLog {
  id: string;
  user_id: string;
  activity_type: string;
  title: string;
  description: string;
  priority: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  category?: string;
  tags: string[];
  metadata: Record<string, any>;
  resource_type?: string;
  resource_id?: string;
  status: string;
  success: boolean;
  error_message?: string;
  timestamp: string;
  duration_ms?: number;
  created_at: string;
}

export interface ActivityLogFilters {
  activity_type?: string;
  priority?: string;
  category?: string;
  resource_type?: string;
  success?: boolean;
  start_date?: string;
  end_date?: string;
  search?: string;
  sort_by?: string;
  sort_order?: "asc" | "desc";
}

export interface ActivityLogListResponse {
  logs: ActivityLog[];
  total_count: number;
  page_size: number;
  page: number;
  has_more: boolean;
  filters_applied: Record<string, any>;
}

export interface ActivityLogStats {
  total_activities: number;
  activities_by_type: Record<string, number>;
  activities_by_priority: Record<string, number>;
  recent_activity_count: number;
  success_rate: number;
  most_active_day?: string;
  most_active_hour?: number;
}

export interface ActivityType {
  value: string;
  label: string;
  category: string;
}

export interface ActivityTypesResponse {
  activity_types: ActivityType[];
  categories: string[];
}

export interface CreateActivityLogRequest {
  activity_type: string;
  title: string;
  description: string;
  priority?: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  category?: string;
  tags?: string[];
  metadata?: Record<string, any>;
  resource_type?: string;
  resource_id?: string;
}

// =============================================================================
// ACTIVITY LOGS API FUNCTIONS
// =============================================================================

/**
 * Fetch activity logs with comprehensive filtering and pagination.
 * 
 * @param page - Page number (1-based)
 * @param pageSize - Number of logs per page
 * @param filters - Filtering options
 * @returns Promise containing paginated activity logs
 */
export const fetchActivityLogs = async (
  page: number = 1,
  pageSize: number = 20,
  filters: ActivityLogFilters = {}
): Promise<ActivityLogListResponse> => {
  try {
    const params = new URLSearchParams();
    
    // Pagination
    params.append("page", page.toString());
    params.append("page_size", pageSize.toString());
    
    // Filters
    if (filters.activity_type) {
      params.append("activity_type", filters.activity_type);
    }
    if (filters.priority) {
      params.append("priority", filters.priority);
    }
    if (filters.category) {
      params.append("category", filters.category);
    }
    if (filters.resource_type) {
      params.append("resource_type", filters.resource_type);
    }
    if (filters.success !== undefined) {
      params.append("success", filters.success.toString());
    }
    if (filters.start_date) {
      params.append("start_date", filters.start_date);
    }
    if (filters.end_date) {
      params.append("end_date", filters.end_date);
    }
    if (filters.search) {
      params.append("search", filters.search);
    }
    if (filters.sort_by) {
      params.append("sort_by", filters.sort_by);
    }
    if (filters.sort_order) {
      params.append("sort_order", filters.sort_order);
    }
    
    const response: AxiosResponse<ActivityLogListResponse> = await axiosInstance.get(
      `/activity-logs/?${params.toString()}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid filter parameters.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch activity logs. Please try again.");
    }
  }
};

/**
 * Get activity statistics and analytics.
 * 
 * @param days - Number of days to analyze (1-365)
 * @returns Promise containing activity statistics
 */
export const getActivityStats = async (days: number = 30): Promise<ActivityLogStats> => {
  try {
    const response: AxiosResponse<ActivityLogStats> = await axiosInstance.get(
      `/activity-logs/stats?days=${days}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error("Invalid date range. Please select between 1-365 days.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get activity statistics. Please try again.");
    }
  }
};

/**
 * Get available activity types and categories.
 * 
 * @returns Promise containing activity types and categories
 */
export const getActivityTypes = async (): Promise<ActivityTypesResponse> => {
  try {
    const response: AxiosResponse<ActivityTypesResponse> = await axiosInstance.get(
      "/activity-logs/types"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get activity types. Please try again.");
    }
  }
};

/**
 * Create a new activity log entry.
 * 
 * @param logRequest - Activity log data
 * @returns Promise containing created activity log
 */
export const createActivityLog = async (
  logRequest: CreateActivityLogRequest
): Promise<ActivityLog> => {
  try {
    const response: AxiosResponse<ActivityLog> = await axiosInstance.post(
      "/activity-logs/",
      logRequest
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid activity log data.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to create activity log. Please try again.");
    }
  }
};

/**
 * Delete an activity log entry.
 * 
 * @param logId - ID of the activity log to delete
 * @returns Promise containing deletion confirmation
 */
export const deleteActivityLog = async (logId: string): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.delete(
      `/activity-logs/${logId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Activity log not found.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.status === 403) {
      throw new Error("You don't have permission to delete this activity log.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to delete activity log. Please try again.");
    }
  }
};

// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

/**
 * Get activity type display information.
 * 
 * @param activityType - Activity type value
 * @returns Display information for the activity type
 */
export const getActivityTypeInfo = (activityType: string): {
  label: string;
  color: string;
  icon: string;
  category: string;
} => {
  const typeInfo: Record<string, any> = {
    // Resume activities
    "UPLOAD": {
      label: "Resume Upload",
      color: "#3b82f6", // blue
      icon: "📄",
      category: "Resume"
    },
    "RESUME_UPDATE": {
      label: "Resume Update",
      color: "#3b82f6",
      icon: "✏️",
      category: "Resume"
    },
    "RESUME_DELETE": {
      label: "Resume Delete",
      color: "#ef4444", // red
      icon: "🗑️",
      category: "Resume"
    },
    
    // Job search activities
    "JOB_SEARCH": {
      label: "Job Search",
      color: "#10b981", // green
      icon: "🔍",
      category: "Job Search"
    },
    "JOB_APPLY": {
      label: "Job Application",
      color: "#10b981",
      icon: "📝",
      category: "Applications"
    },
    "JOB_SAVE": {
      label: "Job Saved",
      color: "#f59e0b", // amber
      icon: "⭐",
      category: "Job Search"
    },
    
    // Application activities
    "APPLICATION": {
      label: "Application",
      color: "#10b981",
      icon: "📋",
      category: "Applications"
    },
    "APPLICATION_SUCCESS": {
      label: "Application Success",
      color: "#10b981",
      icon: "✅",
      category: "Applications"
    },
    "APPLICATION_FAILED": {
      label: "Application Failed",
      color: "#ef4444",
      icon: "❌",
      category: "Applications"
    },
    
    // Scheduler activities
    "SCHEDULER": {
      label: "Scheduler",
      color: "#8b5cf6", // purple
      icon: "⏰",
      category: "Scheduler"
    },
    "SCHEDULER_START": {
      label: "Scheduler Started",
      color: "#10b981",
      icon: "▶️",
      category: "Scheduler"
    },
    "SCHEDULER_PAUSE": {
      label: "Scheduler Paused",
      color: "#f59e0b",
      icon: "⏸️",
      category: "Scheduler"
    },
    "SCHEDULER_RESUME": {
      label: "Scheduler Resumed",
      color: "#10b981",
      icon: "▶️",
      category: "Scheduler"
    },
    "SCHEDULER_RUN": {
      label: "Scheduler Run",
      color: "#8b5cf6",
      icon: "🤖",
      category: "Scheduler"
    },
    
    // Export activities
    "EXPORT": {
      label: "Export",
      color: "#6b7280", // gray
      icon: "📊",
      category: "Export"
    },
    "EXPORT_CSV": {
      label: "CSV Export",
      color: "#6b7280",
      icon: "📊",
      category: "Export"
    },
    "EXPORT_PDF": {
      label: "PDF Export",
      color: "#6b7280",
      icon: "📄",
      category: "Export"
    },
    
    // Authentication activities
    "LOGIN": {
      label: "Login",
      color: "#10b981",
      icon: "🔐",
      category: "Authentication"
    },
    "LOGOUT": {
      label: "Logout",
      color: "#6b7280",
      icon: "🔒",
      category: "Authentication"
    },
    "REGISTER": {
      label: "Registration",
      color: "#3b82f6",
      icon: "👤",
      category: "Authentication"
    },
    
    // Profile activities
    "PROFILE_UPDATE": {
      label: "Profile Update",
      color: "#3b82f6",
      icon: "👤",
      category: "Profile"
    },
    "SETTINGS_UPDATE": {
      label: "Settings Update",
      color: "#6b7280",
      icon: "⚙️",
      category: "Profile"
    },
    
    // System activities
    "ERROR": {
      label: "Error",
      color: "#ef4444",
      icon: "❌",
      category: "System"
    },
    "WARNING": {
      label: "Warning",
      color: "#f59e0b",
      icon: "⚠️",
      category: "System"
    },
    "INFO": {
      label: "Information",
      color: "#3b82f6",
      icon: "ℹ️",
      category: "System"
    }
  };
  
  return typeInfo[activityType] || {
    label: activityType.replace("_", " ").toLowerCase(),
    color: "#6b7280",
    icon: "📝",
    category: "Other"
  };
};

/**
 * Get priority display information.
 * 
 * @param priority - Priority level
 * @returns Display information for the priority
 */
export const getPriorityInfo = (priority: string): {
  label: string;
  color: string;
  bgColor: string;
} => {
  const priorityInfo: Record<string, any> = {
    "LOW": {
      label: "Low",
      color: "#6b7280",
      bgColor: "#f3f4f6"
    },
    "MEDIUM": {
      label: "Medium",
      color: "#3b82f6",
      bgColor: "#dbeafe"
    },
    "HIGH": {
      label: "High",
      color: "#f59e0b",
      bgColor: "#fef3c7"
    },
    "CRITICAL": {
      label: "Critical",
      color: "#ef4444",
      bgColor: "#fee2e2"
    }
  };
  
  return priorityInfo[priority] || priorityInfo["MEDIUM"];
};

/**
 * Format activity timestamp for display.
 * 
 * @param timestamp - ISO timestamp string
 * @returns Formatted time string
 */
export const formatActivityTime = (timestamp: string): string => {
  const date = new Date(timestamp);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  
  // Less than 1 minute
  if (diffMs < 60000) {
    return "Just now";
  }
  
  // Less than 1 hour
  if (diffMs < 3600000) {
    const minutes = Math.floor(diffMs / 60000);
    return `${minutes} minute${minutes !== 1 ? "s" : ""} ago`;
  }
  
  // Less than 1 day
  if (diffMs < 86400000) {
    const hours = Math.floor(diffMs / 3600000);
    return `${hours} hour${hours !== 1 ? "s" : ""} ago`;
  }
  
  // Less than 1 week
  if (diffMs < 604800000) {
    const days = Math.floor(diffMs / 86400000);
    return `${days} day${days !== 1 ? "s" : ""} ago`;
  }
  
  // More than 1 week, show actual date
  return date.toLocaleDateString();
};

/**
 * Format duration for display.
 * 
 * @param durationMs - Duration in milliseconds
 * @returns Formatted duration string
 */
export const formatDuration = (durationMs?: number): string => {
  if (!durationMs) return "N/A";
  
  if (durationMs < 1000) {
    return `${durationMs}ms`;
  } else if (durationMs < 60000) {
    return `${(durationMs / 1000).toFixed(1)}s`;
  } else if (durationMs < 3600000) {
    const minutes = Math.floor(durationMs / 60000);
    const seconds = Math.floor((durationMs % 60000) / 1000);
    return `${minutes}m ${seconds}s`;
  } else {
    const hours = Math.floor(durationMs / 3600000);
    const minutes = Math.floor((durationMs % 3600000) / 60000);
    return `${hours}h ${minutes}m`;
  }
};

/**
 * Get activity grouping by date.
 * 
 * @param logs - Array of activity logs
 * @returns Logs grouped by date
 */
export const groupActivitiesByDate = (logs: ActivityLog[]): Record<string, ActivityLog[]> => {
  const groups: Record<string, ActivityLog[]> = {};
  
  logs.forEach(log => {
    const date = new Date(log.timestamp).toDateString();
    if (!groups[date]) {
      groups[date] = [];
    }
    groups[date].push(log);
  });
  
  return groups;
};

/**
 * Filter activity logs by search term.
 * 
 * @param logs - Array of activity logs
 * @param searchTerm - Search term
 * @returns Filtered logs
 */
export const filterActivitiesBySearch = (logs: ActivityLog[], searchTerm: string): ActivityLog[] => {
  if (!searchTerm.trim()) return logs;
  
  const term = searchTerm.toLowerCase();
  return logs.filter(log =>
    log.title.toLowerCase().includes(term) ||
    log.description.toLowerCase().includes(term) ||
    log.activity_type.toLowerCase().includes(term) ||
    log.category?.toLowerCase().includes(term) ||
    log.tags.some(tag => tag.toLowerCase().includes(term))
  );
};

// Export all functions and types
export type {
  ActivityLog,
  ActivityLogFilters,
  ActivityLogListResponse,
  ActivityLogStats,
  ActivityType,
  ActivityTypesResponse,
  CreateActivityLogRequest
};

export {
  fetchActivityLogs,
  getActivityStats,
  getActivityTypes,
  createActivityLog,
  deleteActivityLog,
  getActivityTypeInfo,
  getPriorityInfo,
  formatActivityTime,
  formatDuration,
  groupActivitiesByDate,
  filterActivitiesBySearch
}; 