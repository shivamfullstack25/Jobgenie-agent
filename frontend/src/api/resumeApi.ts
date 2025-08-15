/**
 * Resume API client for JobGenie frontend.
 * 
 * Handles all resume-related operations including upload, retrieval,
 * multi-resume management, and metadata management with proper error handling and type safety.
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for resume operations
export interface ResumeUploadResponse {
  id: number;
  filename: string;
  parsed: boolean;
  cached: boolean;
  duplicate: boolean;
  message: string;
}

// Type definitions for multi-resume functionality
export interface UserResume {
  id: string;
  filename: string;
  file_size_mb: number;
  content_type: string;
  tags: string[];
  description?: string;
  is_default: boolean;
  is_active: boolean;
  uploaded_at: string;
  updated_at?: string;
  last_used_at?: string;
  application_count: number;
  download_count: number;
  skills_extracted: string[];
  is_analyzed: boolean;
  file_extension: string;
}

export interface UserResumeListResponse {
  resumes: UserResume[];
  total_count: number;
  default_resume_id?: string;
}

export interface ResumeUploadRequest {
  tags?: string[];
  description?: string;
}

export interface ResumeUpdateRequest {
  tags?: string[];
  description?: string;
  is_active?: boolean;
}

export interface MessageResponse {
  message: string;
  data?: any;
}

// Existing type definitions
export interface ResumeMetadata {
  id: number;
  filename: string;
  size_bytes: number;
  uploaded_at: string;
  parsed: boolean;
  full_text?: string;
  name?: string;
  email?: string;
  phone?: string;
  location?: string;
  years_experience?: number;
  education?: string;
  skills?: string;
  parsed_at?: string;
  checksum_sha256: string;
  cached: boolean;
}

export interface ResumeResponse {
  metadata: ResumeMetadata;
  insights?: any;
  success: boolean;
  message: string;
}

export interface ResumeListResponse {
  resumes: ResumeMetadata[];
  total_count: number;
  message: string;
}

// =============================================================================
// MULTI-RESUME MANAGEMENT FUNCTIONS
// =============================================================================

/**
 * Upload a new resume with optional tags and description.
 * 
 * @param file - The resume file to upload
 * @param tags - Optional tags for categorization
 * @param description - Optional description
 * @returns Promise containing upload response
 */
export const uploadResumeWithMetadata = async (
  file: File, 
  tags: string[] = [],
  description?: string
): Promise<MessageResponse> => {
  try {
    // Validate file before upload
    const allowedTypes = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/msword',
      'text/plain',
      'application/rtf'
    ];
    
    if (!allowedTypes.includes(file.type)) {
      throw new Error('Unsupported file type. Please upload PDF, DOCX, DOC, TXT, or RTF files.');
    }
    
    // Check file size (10MB limit)
    const maxSize = 10 * 1024 * 1024; // 10MB in bytes
    if (file.size > maxSize) {
      throw new Error('File size exceeds 10MB limit. Please upload a smaller file.');
    }
    
    const formData = new FormData();
    formData.append("file", file);
    
    // Add tags as comma-separated string
    if (tags.length > 0) {
      formData.append("tags", tags.join(','));
    }
    
    // Add description
    if (description) {
      formData.append("description", description);
    }
    
    const response: AxiosResponse<MessageResponse> = await axiosInstance.post(
      "/resumes/upload",
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
        timeout: 60000, // 60 second timeout for file upload
      }
    );
    
    return response.data;
  } catch (error: any) {
    // Enhanced error handling with specific messages
    if (error.response?.status === 413) {
      throw new Error('File too large. Maximum size allowed is 10MB.');
    } else if (error.response?.status === 415) {
      throw new Error('Unsupported file type. Please upload PDF, DOCX, DOC, TXT, or RTF files.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.status === 409) {
      throw new Error('This resume already exists. Please upload a different file.');
    } else if (error.response?.status === 507) {
      throw new Error('Storage quota exceeded. Please delete some resumes first.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else if (error.message) {
      throw new Error(error.message);
    } else {
      throw new Error('Failed to upload resume. Please try again.');
    }
  }
};

/**
 * Get all resumes for the current user.
 * 
 * @param includeInactive - Whether to include inactive resumes
 * @returns Promise containing user resumes
 */
export const getAllUserResumes = async (includeInactive: boolean = false): Promise<UserResumeListResponse> => {
  try {
    const params = new URLSearchParams();
    if (includeInactive) {
      params.append('include_inactive', 'true');
    }
    
    const response: AxiosResponse<UserResumeListResponse> = await axiosInstance.get(
      `/resumes/?${params.toString()}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to fetch resumes. Please try again.');
    }
  }
};

/**
 * Get detailed information about a specific resume.
 * 
 * @param resumeId - ID of the resume
 * @returns Promise containing resume details
 */
export const getResumeDetails = async (resumeId: string): Promise<UserResume> => {
  try {
    const response: AxiosResponse<UserResume> = await axiosInstance.get(
      `/resumes/${resumeId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to fetch resume details. Please try again.');
    }
  }
};

/**
 * Set a resume as the default for auto-apply.
 * 
 * @param resumeId - ID of the resume to set as default
 * @returns Promise containing success message
 */
export const setDefaultResume = async (resumeId: string): Promise<MessageResponse> => {
  try {
    const response: AxiosResponse<MessageResponse> = await axiosInstance.patch(
      `/resumes/${resumeId}/default`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to set default resume. Please try again.');
    }
  }
};

/**
 * Update resume metadata (tags, description, active status).
 * 
 * @param resumeId - ID of the resume to update
 * @param updateData - Data to update
 * @returns Promise containing success message
 */
export const updateResumeMetadata = async (
  resumeId: string, 
  updateData: ResumeUpdateRequest
): Promise<MessageResponse> => {
  try {
    const response: AxiosResponse<MessageResponse> = await axiosInstance.patch(
      `/resumes/${resumeId}`,
      updateData
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to update resume. Please try again.');
    }
  }
};

/**
 * Delete a resume.
 * 
 * @param resumeId - ID of the resume to delete
 * @returns Promise containing success message
 */
export const deleteResume = async (resumeId: string): Promise<MessageResponse> => {
  try {
    const response: AxiosResponse<MessageResponse> = await axiosInstance.delete(
      `/resumes/${resumeId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found.');
    } else if (error.response?.status === 400) {
      throw new Error('Cannot delete your only resume. Upload another resume first.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to delete resume. Please try again.');
    }
  }
};

/**
 * Download a resume file.
 * 
 * @param resumeId - ID of the resume to download
 * @param filename - Original filename for download
 * @returns Promise containing blob data
 */
export const downloadResume = async (resumeId: string, filename: string): Promise<void> => {
  try {
    const response = await axiosInstance.get(
      `/resumes/${resumeId}/download`,
      {
        responseType: 'blob',
      }
    );
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume file not found.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else {
      throw new Error('Failed to download resume. Please try again.');
    }
  }
};

// =============================================================================
// LEGACY FUNCTIONS (keeping for backwards compatibility)
// =============================================================================

/**
 * Upload a resume file to the backend for parsing and analysis.
 * 
 * @param file - The resume file to upload (PDF, DOCX, DOC, TXT)
 * @returns Promise containing upload response with resume ID and metadata
 */
export const uploadResume = async (file: File): Promise<ResumeUploadResponse> => {
  try {
    // Validate file before upload
    const allowedTypes = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/msword',
      'text/plain'
    ];
    
    if (!allowedTypes.includes(file.type)) {
      throw new Error('Unsupported file type. Please upload PDF, DOCX, DOC, or TXT files.');
    }
    
    // Check file size (5MB limit)
    const maxSize = 5 * 1024 * 1024; // 5MB in bytes
    if (file.size > maxSize) {
      throw new Error('File size exceeds 5MB limit. Please upload a smaller file.');
    }
    
    const formData = new FormData();
    formData.append("file", file);
    
    const response: AxiosResponse<ResumeUploadResponse> = await axiosInstance.post(
      "/resumes/upload",
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
        timeout: 30000, // 30 second timeout for file upload
      }
    );
    
    return response.data;
  } catch (error: any) {
    // Enhanced error handling with specific messages
    if (error.response?.status === 413) {
      throw new Error('File too large. Maximum size allowed is 5MB.');
    } else if (error.response?.status === 415) {
      throw new Error('Unsupported file type. Please upload PDF, DOCX, DOC, or TXT files.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else if (error.message) {
      throw new Error(error.message);
    } else {
      throw new Error('Failed to upload resume. Please try again.');
    }
  }
};

/**
 * Get a specific resume by ID with its metadata.
 * 
 * @param resumeId - The ID of the resume to retrieve
 * @returns Promise containing resume metadata
 */
export const getResume = async (resumeId: number): Promise<ResumeResponse> => {
  try {
    const response: AxiosResponse<ResumeResponse> = await axiosInstance.get(
      `/resumes/${resumeId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found. Please check the resume ID.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to retrieve resume. Please try again.');
    }
  }
};

/**
 * Get all resumes for the current user.
 * 
 * @returns Promise containing list of user's resumes
 */
export const getResumes = async (): Promise<ResumeListResponse> => {
  try {
    const response: AxiosResponse<ResumeListResponse> = await axiosInstance.get(
      "/resumes/"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to retrieve resumes. Please try again.');
    }
  }
};

/**
 * Delete a resume by ID.
 * 
 * @param resumeId - The ID of the resume to delete
 * @returns Promise containing deletion confirmation
 */
export const deleteResumeById = async (resumeId: number): Promise<any> => {
  try {
    const response: AxiosResponse<any> = await axiosInstance.delete(
      `/resumes/${resumeId}`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found. It may have already been deleted.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to delete resume. Please try again.');
    }
  }
};

/**
 * Generate AI-powered insights for a resume.
 * 
 * @param resumeId - Resume ID to analyze
 * @returns Promise containing resume insights
 */
export const generateResumeInsights = async (resumeId: number): Promise<any> => {
  try {
    const response: AxiosResponse<any> = await axiosInstance.post(
      `/resumes/${resumeId}/insights`
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found. Please check the resume ID.');
    } else if (error.response?.status === 400) {
      throw new Error('Resume has not been parsed yet. Please wait for parsing to complete.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.status === 402) {
      throw new Error('AI features require a premium subscription.');
    } else if (error.response?.status === 429) {
      throw new Error('Too many requests. Please wait a moment before trying again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to generate insights. Please try again.');
    }
  }
};

/**
 * Generate a cover letter for a specific job.
 * 
 * @param resumeId - Resume ID to base the cover letter on
 * @param jobDescription - Job description to tailor the cover letter to
 * @param customizations - Optional customizations for the cover letter
 * @returns Promise containing the generated cover letter
 */
export const generateCoverLetter = async (
  resumeId: number,
  jobDescription: string,
  customizations?: any
): Promise<any> => {
  try {
    const response: AxiosResponse<any> = await axiosInstance.post(
      `/resumes/${resumeId}/cover-letter`,
      {
        job_description: jobDescription,
        customizations: customizations || {}
      }
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found. Please check the resume ID.');
    } else if (error.response?.status === 400) {
      throw new Error('Invalid job description or resume not parsed yet.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.status === 402) {
      throw new Error('Cover letter generation requires a premium subscription.');
    } else if (error.response?.status === 429) {
      throw new Error('Too many requests. Please wait a moment before trying again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to generate cover letter. Please try again.');
    }
  }
};

/**
 * Get job matches for a resume.
 * 
 * @param resumeId - Resume ID to match against jobs
 * @param preferences - Job search preferences
 * @returns Promise containing job matches
 */
export const getJobMatches = async (
  resumeId: number,
  preferences: Record<string, any> = {}
): Promise<any> => {
  try {
    const response: AxiosResponse<any> = await axiosInstance.post(
      `/resumes/${resumeId}/job-matches`,
      {
        preferences: preferences
      }
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error('Resume not found. Please check the resume ID.');
    } else if (error.response?.status === 400) {
      throw new Error('Resume has not been parsed yet or invalid preferences.');
    } else if (error.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    } else if (error.response?.status === 402) {
      throw new Error('Job matching requires a premium subscription.');
    } else if (error.response?.status === 429) {
      throw new Error('Too many requests. Please wait a moment before trying again.');
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error('Failed to find job matches. Please try again.');
    }
  }
};

/**
 * Generate AI-powered insights for a resume (alias for existing function).
 * 
 * @param resumeId - Resume ID to analyze
 * @returns Promise containing resume insights
 */
export const generateInsights = async (resumeId: number): Promise<any> => {
  return generateResumeInsights(resumeId);
};

/**
 * Utility function to validate file types and sizes.
 * 
 * @param file - File to validate
 * @param maxSizeMB - Maximum size in MB (default: 10)
 * @returns Validation result
 */
export const validateResumeFile = (file: File, maxSizeMB: number = 10): { valid: boolean; error?: string } => {
  const allowedTypes = [
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/msword',
    'text/plain',
    'application/rtf'
  ];
  
  const allowedExtensions = ['.pdf', '.docx', '.doc', '.txt', '.rtf'];
  
  if (!allowedTypes.includes(file.type)) {
    const extension = file.name.toLowerCase().split('.').pop();
    if (!extension || !allowedExtensions.includes(`.${extension}`)) {
      return {
        valid: false,
        error: 'Unsupported file type. Please upload PDF, DOCX, DOC, TXT, or RTF files.'
      };
    }
  }
  
  const maxSize = maxSizeMB * 1024 * 1024;
  if (file.size > maxSize) {
    return {
      valid: false,
      error: `File size exceeds ${maxSizeMB}MB limit. Please upload a smaller file.`
    };
  }
  
  return { valid: true };
};

/**
 * Find job matches with simplified interface.
 * 
 * @param resumeId - Resume ID to match against jobs
 * @param preferences - Job search preferences as key-value pairs
 * @returns Promise containing job matches
 */
export const findJobMatches = async (
  resumeId: number,
  preferences: Record<string, any> = {}
): Promise<any> => {
  return getJobMatches(resumeId, preferences);
};

// Export all functions and types
export type {
  ResumeUploadResponse,
  ResumeMetadata,
  ResumeResponse,
  ResumeListResponse,
  UserResume,
  UserResumeListResponse,
  ResumeUploadRequest,
  ResumeUpdateRequest,
  MessageResponse,
};

// Export new multi-resume functions as the primary interface
export {
  uploadResumeWithMetadata as uploadResume,
  getAllUserResumes as getAllResumes,
  setDefaultResume,
  updateResumeMetadata,
  deleteResume,
  downloadResume,
  getResumeDetails,
  validateResumeFile,
};

// Export legacy functions for backwards compatibility
export {
  uploadResume as uploadResumeLegacy,
  getResume,
  getResumes,
  deleteResumeById,
  generateResumeInsights,
  generateCoverLetter,
  getJobMatches,
  generateInsights,
  findJobMatches,
}; 