/**
 * Export API Client for JobGenie Frontend.
 * 
 * Provides comprehensive export functionality for downloading user data
 * in various formats (PDF, CSV, Excel) with advanced filtering, progress
 * tracking, and error handling.
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for export functionality
export enum ExportType {
  JOB_MATCHES = "job_matches",
  APPLICATION_LOGS = "application_logs",
  RESUMES_DATA = "resumes_data",
  COVER_LETTERS = "cover_letters",
  ANALYTICS_REPORT = "analytics_report"
}

export enum ExportFormat {
  PDF = "pdf",
  CSV = "csv",
  EXCEL = "xlsx",
  JSON = "json"
}

export enum ExportStatus {
  PENDING = "pending",
  PROCESSING = "processing",
  COMPLETED = "completed",
  FAILED = "failed",
  EXPIRED = "expired"
}

export interface ExportRequestCreate {
  export_type: ExportType;
  export_format: ExportFormat;
  filters?: Record<string, any>;
  options?: Record<string, any>;
}

export interface ExportRequestResponse {
  id: string;
  export_type: ExportType;
  export_format: ExportFormat;
  status: ExportStatus;
  requested_at: string;
  estimated_completion_time?: number;
  download_url?: string;
}

export interface ExportStatusResponse {
  id: string;
  export_type: ExportType;
  export_format: ExportFormat;
  status: ExportStatus;
  requested_at: string;
  started_at?: string;
  completed_at?: string;
  expires_at?: string;
  filename?: string;
  file_size?: number;
  download_url?: string;
  record_count?: number;
  processing_time_seconds?: number;
  error_message?: string;
  filters?: Record<string, any>;
  options?: Record<string, any>;
}

export interface ExportListResponse {
  exports: ExportStatusResponse[];
  total_count: number;
  active_exports: number;
  completed_exports: number;
  failed_exports: number;
}

export interface JobMatchesFilter {
  date_from?: string;
  date_to?: string;
  platforms?: string[];
  min_match_score?: number;
  max_match_score?: number;
  job_types?: string[];
  locations?: string[];
  companies?: string[];
  applied_only?: boolean;
  remote_only?: boolean;
  salary_min?: number;
  salary_max?: number;
}

export interface ApplicationLogsFilter {
  date_from?: string;
  date_to?: string;
  platforms?: string[];
  statuses?: string[];
  companies?: string[];
  session_ids?: string[];
  successful_only?: boolean;
  failed_only?: boolean;
  resume_used?: string;
}

export interface PDFExportOptions {
  template?: "professional" | "minimal" | "detailed";
  page_orientation?: "portrait" | "landscape";
  include_cover_page?: boolean;
  include_summary?: boolean;
  include_charts?: boolean;
  color_scheme?: "blue" | "green" | "purple" | "grayscale";
  font_size?: "small" | "normal" | "large";
  logo_url?: string;
  company_info?: Record<string, string>;
}

export interface CSVExportOptions {
  delimiter?: string;
  include_headers?: boolean;
  date_format?: string;
  encoding?: string;
  quote_style?: "minimal" | "all" | "non_numeric";
}

// =============================================================================
// EXPORT REQUEST FUNCTIONS
// =============================================================================

/**
 * Create a new export request.
 * 
 * @param request - Export request configuration
 * @returns Promise containing export request response
 */
export const createExportRequest = async (request: ExportRequestCreate): Promise<ExportRequestResponse> => {
  try {
    const response: AxiosResponse<ExportRequestResponse> = await axiosInstance.post(
      "/exports/request",
      request
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 409) {
      throw new Error("An export of this type is already in progress. Please wait for it to complete.");
    } else if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid export request parameters.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to create export request. Please try again.");
    }
  }
};

/**
 * Get user's export history with filtering.
 * 
 * @param statusFilter - Filter by export status
 * @param typeFilter - Filter by export type
 * @param limit - Maximum number of results
 * @param offset - Number of results to skip
 * @returns Promise containing list of exports
 */
export const getUserExports = async (
  statusFilter?: ExportStatus,
  typeFilter?: ExportType,
  limit: number = 50,
  offset: number = 0
): Promise<ExportListResponse> => {
  try {
    const params = new URLSearchParams();
    if (statusFilter) params.append("status_filter", statusFilter);
    if (typeFilter) params.append("export_type_filter", typeFilter);
    params.append("limit", limit.toString());
    params.append("offset", offset.toString());
    
    const response: AxiosResponse<ExportListResponse> = await axiosInstance.get(
      `/exports/?${params.toString()}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to retrieve exports. Please try again.");
    }
  }
};

/**
 * Get the status of a specific export request.
 * 
 * @param exportId - ID of the export request
 * @returns Promise containing export status
 */
export const getExportStatus = async (exportId: string): Promise<ExportStatusResponse> => {
  try {
    const response: AxiosResponse<ExportStatusResponse> = await axiosInstance.get(
      `/exports/${exportId}/status`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Export request not found.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get export status. Please try again.");
    }
  }
};

/**
 * Download a completed export file.
 * 
 * @param exportId - ID of the export request
 * @param filename - Optional custom filename
 * @returns Promise that resolves when download starts
 */
export const downloadExport = async (exportId: string, filename?: string): Promise<void> => {
  try {
    const response = await axiosInstance.get(
      `/exports/${exportId}/download`,
      {
        responseType: 'blob',
      }
    );
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    
    // Use provided filename or extract from response headers
    const downloadFilename = filename || 
      response.headers['content-disposition']?.split('filename=')[1]?.replace(/"/g, '') ||
      `export_${exportId}.${getFileExtensionFromContentType(response.headers['content-type'])}`;
    
    link.setAttribute('download', downloadFilename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Export file not found or has been deleted.");
    } else if (error.response?.status === 410) {
      throw new Error("Export file has expired. Please create a new export request.");
    } else if (error.response?.status === 400) {
      throw new Error("Export is not ready for download yet. Please wait for processing to complete.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else {
      throw new Error("Failed to download export. Please try again.");
    }
  }
};

/**
 * Delete an export request and its associated file.
 * 
 * @param exportId - ID of the export request
 * @returns Promise containing success message
 */
export const deleteExport = async (exportId: string): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.delete(
      `/exports/${exportId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("Export request not found.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to delete export. Please try again.");
    }
  }
};

// =============================================================================
// QUICK EXPORT FUNCTIONS (Legacy/Immediate Download)
// =============================================================================

/**
 * Export job matches as CSV (immediate download).
 * 
 * @param filters - Optional filters for job matches
 * @returns Promise that resolves when download starts
 */
export const exportJobMatchesCSV = async (filters?: {
  dateFrom?: string;
  dateTo?: string;
  platform?: string;
  minScore?: number;
}): Promise<void> => {
  try {
    const params = new URLSearchParams();
    if (filters?.dateFrom) params.append("date_from", filters.dateFrom);
    if (filters?.dateTo) params.append("date_to", filters.dateTo);
    if (filters?.platform) params.append("platform", filters.platform);
    if (filters?.minScore !== undefined) params.append("min_score", filters.minScore.toString());
    
    const response = await axiosInstance.get(
      `/exports/job-matches/csv?${params.toString()}`,
      {
        responseType: "blob",
      }
    );
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    
    // Extract filename from response headers or use default
    const filename = response.headers['content-disposition']?.split('filename=')[1]?.replace(/"/g, '') ||
      `jobgenie_job_matches_${new Date().toISOString().split('T')[0]}.csv`;
    
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("No job matches found for the specified criteria.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to export job matches. Please try again.");
    }
  }
};

/**
 * Export application logs as PDF (immediate download).
 * 
 * @param filters - Optional filters for application logs
 * @returns Promise that resolves when download starts
 */
export const exportApplicationLogsPDF = async (filters?: {
  dateFrom?: string;
  dateTo?: string;
  platform?: string;
  status?: string;
}): Promise<void> => {
  try {
    const params = new URLSearchParams();
    if (filters?.dateFrom) params.append("date_from", filters.dateFrom);
    if (filters?.dateTo) params.append("date_to", filters.dateTo);
    if (filters?.platform) params.append("platform", filters.platform);
    if (filters?.status) params.append("status_filter", filters.status);
    
    const response = await axiosInstance.get(
      `/exports/application-logs/pdf?${params.toString()}`,
      {
        responseType: "blob",
      }
    );
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    
    // Extract filename from response headers or use default
    const filename = response.headers['content-disposition']?.split('filename=')[1]?.replace(/"/g, '') ||
      `jobgenie_application_logs_${new Date().toISOString().split('T')[0]}.pdf`;
    
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("No application logs found for the specified criteria.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to export application logs. Please try again.");
    }
  }
};

// =============================================================================
// ADVANCED EXPORT FUNCTIONS
// =============================================================================

/**
 * Create a job matches export with advanced filtering and options.
 * 
 * @param format - Export format (PDF, CSV, Excel)
 * @param filters - Advanced filters for job matches
 * @param options - Format-specific options
 * @returns Promise containing export request response
 */
export const createJobMatchesExport = async (
  format: ExportFormat,
  filters?: JobMatchesFilter,
  options?: PDFExportOptions | CSVExportOptions
): Promise<ExportRequestResponse> => {
  return createExportRequest({
    export_type: ExportType.JOB_MATCHES,
    export_format: format,
    filters,
    options
  });
};

/**
 * Create an application logs export with advanced filtering and options.
 * 
 * @param format - Export format (PDF, CSV, Excel)
 * @param filters - Advanced filters for application logs
 * @param options - Format-specific options
 * @returns Promise containing export request response
 */
export const createApplicationLogsExport = async (
  format: ExportFormat,
  filters?: ApplicationLogsFilter,
  options?: PDFExportOptions | CSVExportOptions
): Promise<ExportRequestResponse> => {
  return createExportRequest({
    export_type: ExportType.APPLICATION_LOGS,
    export_format: format,
    filters,
    options
  });
};

/**
 * Create a resumes data export.
 * 
 * @param format - Export format (PDF, CSV, Excel)
 * @param options - Format-specific options
 * @returns Promise containing export request response
 */
export const createResumesDataExport = async (
  format: ExportFormat,
  options?: PDFExportOptions | CSVExportOptions
): Promise<ExportRequestResponse> => {
  return createExportRequest({
    export_type: ExportType.RESUMES_DATA,
    export_format: format,
    options
  });
};

/**
 * Create an analytics report export.
 * 
 * @param format - Export format (PDF, Excel)
 * @param dateRange - Date range for analytics
 * @param options - Format-specific options
 * @returns Promise containing export request response
 */
export const createAnalyticsReportExport = async (
  format: ExportFormat,
  dateRange?: { from: string; to: string },
  options?: PDFExportOptions
): Promise<ExportRequestResponse> => {
  return createExportRequest({
    export_type: ExportType.ANALYTICS_REPORT,
    export_format: format,
    filters: dateRange ? { date_from: dateRange.from, date_to: dateRange.to } : undefined,
    options
  });
};

// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

/**
 * Poll export status until completion or failure.
 * 
 * @param exportId - ID of the export request
 * @param onProgress - Callback for progress updates
 * @param maxWaitTime - Maximum time to wait in seconds (default: 300)
 * @param pollInterval - Polling interval in seconds (default: 2)
 * @returns Promise containing final export status
 */
export const pollExportStatus = async (
  exportId: string,
  onProgress?: (status: ExportStatusResponse) => void,
  maxWaitTime: number = 300,
  pollInterval: number = 2
): Promise<ExportStatusResponse> => {
  const startTime = Date.now();
  
  while (Date.now() - startTime < maxWaitTime * 1000) {
    try {
      const status = await getExportStatus(exportId);
      
      // Call progress callback if provided
      if (onProgress) {
        onProgress(status);
      }
      
      // Check if export is complete
      if (status.status === ExportStatus.COMPLETED) {
        return status;
      } else if (status.status === ExportStatus.FAILED) {
        throw new Error(status.error_message || "Export failed");
      } else if (status.status === ExportStatus.EXPIRED) {
        throw new Error("Export request has expired");
      }
      
      // Wait before next poll
      await new Promise(resolve => setTimeout(resolve, pollInterval * 1000));
      
    } catch (error) {
      // If it's not a network error, re-throw
      if (error instanceof Error && !error.message.includes("Network")) {
        throw error;
      }
      
      // For network errors, continue polling
      await new Promise(resolve => setTimeout(resolve, pollInterval * 1000));
    }
  }
  
  throw new Error("Export timed out. Please check the status manually.");
};

/**
 * Get file extension from content type.
 * 
 * @param contentType - MIME content type
 * @returns File extension
 */
export const getFileExtensionFromContentType = (contentType: string): string => {
  const typeMap: Record<string, string> = {
    "application/pdf": "pdf",
    "text/csv": "csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/json": "json"
  };
  
  return typeMap[contentType] || "bin";
};

/**
 * Format file size for display.
 * 
 * @param bytes - File size in bytes
 * @returns Formatted file size string
 */
export const formatFileSize = (bytes?: number): string => {
  if (!bytes) return "0 B";
  
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${sizes[i]}`;
};

/**
 * Get export type display name.
 * 
 * @param exportType - Export type enum value
 * @returns Human-readable display name
 */
export const getExportTypeDisplayName = (exportType: ExportType): string => {
  const displayNames: Record<ExportType, string> = {
    [ExportType.JOB_MATCHES]: "Job Matches",
    [ExportType.APPLICATION_LOGS]: "Application History",
    [ExportType.RESUMES_DATA]: "Resume Collection",
    [ExportType.COVER_LETTERS]: "Cover Letters",
    [ExportType.ANALYTICS_REPORT]: "Analytics Report"
  };
  
  return displayNames[exportType] || exportType.replace(/_/g, " ");
};

/**
 * Get export status color for UI display.
 * 
 * @param status - Export status
 * @returns Color class or hex code
 */
export const getExportStatusColor = (status: ExportStatus): string => {
  const colors: Record<ExportStatus, string> = {
    [ExportStatus.PENDING]: "#f59e0b",      // amber
    [ExportStatus.PROCESSING]: "#3b82f6",   // blue
    [ExportStatus.COMPLETED]: "#10b981",    // green
    [ExportStatus.FAILED]: "#ef4444",       // red
    [ExportStatus.EXPIRED]: "#6b7280"       // gray
  };
  
  return colors[status] || "#6b7280";
};

/**
 * Validate export request before submission.
 * 
 * @param request - Export request to validate
 * @returns Validation result
 */
export const validateExportRequest = (request: ExportRequestCreate): { valid: boolean; errors: string[] } => {
  const errors: string[] = [];
  
  // Check required fields
  if (!request.export_type) {
    errors.push("Export type is required");
  }
  
  if (!request.export_format) {
    errors.push("Export format is required");
  }
  
  // Validate export type and format combination
  if (request.export_type === ExportType.ANALYTICS_REPORT && request.export_format === ExportFormat.CSV) {
    errors.push("Analytics reports are not available in CSV format");
  }
  
  // Validate filters if provided
  if (request.filters) {
    const filters = request.filters as any;
    
    if (filters.date_from && filters.date_to) {
      const fromDate = new Date(filters.date_from);
      const toDate = new Date(filters.date_to);
      
      if (isNaN(fromDate.getTime()) || isNaN(toDate.getTime())) {
        errors.push("Invalid date format. Use YYYY-MM-DD format.");
      } else if (fromDate > toDate) {
        errors.push("Start date must be before end date");
      }
    }
    
    if (filters.min_match_score !== undefined && (filters.min_match_score < 0 || filters.min_match_score > 100)) {
      errors.push("Match score must be between 0 and 100");
    }
    
    if (filters.max_match_score !== undefined && (filters.max_match_score < 0 || filters.max_match_score > 100)) {
      errors.push("Match score must be between 0 and 100");
    }
    
    if (filters.min_match_score !== undefined && filters.max_match_score !== undefined && 
        filters.min_match_score > filters.max_match_score) {
      errors.push("Minimum match score must be less than maximum match score");
    }
  }
  
  return {
    valid: errors.length === 0,
    errors
  };
};

// Export all functions and types
export type {
  ExportRequestCreate,
  ExportRequestResponse,
  ExportStatusResponse,
  ExportListResponse,
  JobMatchesFilter,
  ApplicationLogsFilter,
  PDFExportOptions,
  CSVExportOptions
};

// Export main functions
export {
  createExportRequest,
  getUserExports,
  getExportStatus,
  downloadExport,
  deleteExport,
  exportJobMatchesCSV,
  exportApplicationLogsPDF,
  createJobMatchesExport,
  createApplicationLogsExport,
  createResumesDataExport,
  createAnalyticsReportExport,
  pollExportStatus,
  getFileExtensionFromContentType,
  formatFileSize,
  getExportTypeDisplayName,
  getExportStatusColor,
  validateExportRequest
}; 