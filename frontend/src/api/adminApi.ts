/**
 * Admin API Client for JobGenie Frontend.
 * 
 * Handles all admin-related operations including dashboard metrics,
 * user management, analytics, and system monitoring with proper
 * error handling and type safety.
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for admin operations
export interface AdminSummary {
  total_users: number;
  total_resumes: number;
  total_applications: number;
  total_insights_generated: number;
  total_cover_letters: number;
  total_job_matches: number;
  active_users_today: number;
  active_users_week: number;
  resumes_uploaded_today: number;
  resumes_uploaded_week: number;
  average_resume_size: number;
  top_job_sources: Array<{
    source: string;
    count: number;
  }>;
  processing_stats: {
    total_processing_time: number;
    average_processing_time: number;
    fastest_processing_time: number;
    slowest_processing_time: number;
  };
  error_rates: {
    parsing_errors: number;
    api_errors: number;
    total_requests: number;
    error_percentage: number;
  };
  storage_usage: {
    total_files_size: number;
    average_file_size: number;
    largest_file_size: number;
  };
  recent_activity: Array<{
    timestamp: string;
    user_id: number;
    action: string;
    details: string;
  }>;
}

export interface UserDetails {
  id: number;
  email: string;
  full_name?: string;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
  last_login?: string;
  resume_count: number;
  total_insights: number;
  total_cover_letters: number;
  total_job_searches: number;
}

export interface UserListResponse {
  users: UserDetails[];
  total: number;
  page: number;
  limit: number;
}

export interface SystemHealth {
  status: "healthy" | "warning" | "critical";
  uptime: number;
  cpu_usage: number;
  memory_usage: number;
  disk_usage: number;
  database_status: "connected" | "disconnected";
  redis_status: "connected" | "disconnected";
  api_response_time: number;
  error_rate_5m: number;
  active_connections: number;
}

export interface AnalyticsData {
  user_growth: Array<{
    date: string;
    new_users: number;
    total_users: number;
  }>;
  resume_analytics: Array<{
    date: string;
    uploads: number;
    successful_parses: number;
    failed_parses: number;
  }>;
  feature_usage: {
    insights_generated: number;
    cover_letters_created: number;
    job_searches_performed: number;
    downloads: number;
  };
  performance_metrics: Array<{
    endpoint: string;
    avg_response_time: number;
    request_count: number;
    error_count: number;
  }>;
}

/**
 * Get admin dashboard summary with comprehensive metrics.
 * 
 * @returns Promise containing dashboard summary data
 */
export const getAdminSummary = async (): Promise<AdminSummary> => {
  try {
    const response: AxiosResponse<AdminSummary> = await axiosInstance.get("/admin/summary");
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to view this data.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch admin summary. Please try again.");
    }
  }
};

/**
 * Get detailed user list with pagination and filtering.
 * 
 * @param skip - Number of users to skip (for pagination)
 * @param limit - Maximum number of users to return
 * @param search - Optional search term for filtering users
 * @param active_only - Filter for active users only
 * @returns Promise containing paginated user list
 */
export const getUsers = async (
  skip: number = 0,
  limit: number = 50,
  search?: string,
  active_only?: boolean
): Promise<UserListResponse> => {
  try {
    const params = new URLSearchParams({
      skip: skip.toString(),
      limit: limit.toString(),
    });
    
    if (search) params.append("search", search);
    if (active_only) params.append("active_only", "true");

    const response: AxiosResponse<UserListResponse> = await axiosInstance.get(
      `/admin/users?${params.toString()}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to view user data.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch users. Please try again.");
    }
  }
};

/**
 * Get detailed information about a specific user.
 * 
 * @param userId - ID of the user to fetch
 * @returns Promise containing user details
 */
export const getUserById = async (userId: number): Promise<UserDetails> => {
  try {
    const response: AxiosResponse<UserDetails> = await axiosInstance.get(
      `/admin/users/${userId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("User not found.");
    } else if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to view this user.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch user details. Please try again.");
    }
  }
};

/**
 * Update user status (activate/deactivate).
 * 
 * @param userId - ID of the user to update
 * @param isActive - New active status
 * @returns Promise indicating success
 */
export const updateUserStatus = async (userId: number, isActive: boolean): Promise<void> => {
  try {
    await axiosInstance.patch(`/admin/users/${userId}`, {
      is_active: isActive,
    });
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("User not found.");
    } else if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to modify users.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update user status. Please try again.");
    }
  }
};

/**
 * Get system health and performance metrics.
 * 
 * @returns Promise containing system health data
 */
export const getSystemHealth = async (): Promise<SystemHealth> => {
  try {
    const response: AxiosResponse<SystemHealth> = await axiosInstance.get("/admin/health");
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to view system health.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch system health. Please try again.");
    }
  }
};

/**
 * Get analytics data for charts and insights.
 * 
 * @param days - Number of days to include in analytics (default: 30)
 * @returns Promise containing analytics data
 */
export const getAnalytics = async (days: number = 30): Promise<AnalyticsData> => {
  try {
    const response: AxiosResponse<AnalyticsData> = await axiosInstance.get(
      `/admin/analytics?days=${days}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to view analytics.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch analytics. Please try again.");
    }
  }
};

/**
 * Delete a user and all associated data.
 * 
 * @param userId - ID of the user to delete
 * @returns Promise indicating success
 */
export const deleteUser = async (userId: number): Promise<void> => {
  try {
    await axiosInstance.delete(`/admin/users/${userId}`);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("User not found.");
    } else if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to delete users.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to delete user. Please try again.");
    }
  }
};

/**
 * Bulk delete multiple users.
 * 
 * @param userIds - Array of user IDs to delete
 * @returns Promise containing deletion results
 */
export const bulkDeleteUsers = async (userIds: number[]): Promise<{
  deleted: number[];
  failed: Array<{ id: number; error: string }>;
}> => {
  try {
    const response = await axiosInstance.post("/admin/users/bulk-delete", {
      user_ids: userIds,
    });
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to delete users.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to delete users. Please try again.");
    }
  }
};

/**
 * Send system notification to all users.
 * 
 * @param title - Notification title
 * @param message - Notification message
 * @param type - Notification type (info, warning, error)
 * @returns Promise indicating success
 */
export const sendSystemNotification = async (
  title: string,
  message: string,
  type: "info" | "warning" | "error" = "info"
): Promise<void> => {
  try {
    await axiosInstance.post("/admin/notifications", {
      title,
      message,
      type,
    });
  } catch (error: any) {
    if (error.response?.status === 403) {
      throw new Error("Admin access required. You don't have permission to send notifications.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to send notification. Please try again.");
    }
  }
};

// Export all types
export type {
  AdminSummary,
  UserDetails,
  UserListResponse,
  SystemHealth,
  AnalyticsData,
}; 