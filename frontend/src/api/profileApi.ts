/**
 * Profile Management API Client for JobGenie Frontend.
 * 
 * Provides comprehensive profile management functionality including:
 * - User profile information retrieval and updates
 * - Avatar upload and management with image optimization
 * - Job preferences and settings management
 * - Privacy and notification preferences
 * - Profile completion tracking and suggestions
 */

import { axiosInstance } from "@/api/axiosInstance";
import { AxiosResponse } from "axios";

// Type definitions for profile management
export interface ProfileData {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  display_name?: string;
  full_name: string;
  bio?: string;
  avatar_url?: string;
  current_position?: string;
  current_company?: string;
  years_of_experience?: number;
  education_level?: string;
  phone_number?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  preferred_locations: string[];
  preferred_job_types: string[];
  preferred_industries: string[];
  skills: string[];
  salary_expectations?: Record<string, any>;
  job_preferences: Record<string, any>;
  notification_preferences: Record<string, any>;
  privacy_settings: Record<string, any>;
  profile_completed: boolean;
  profile_completion_percentage: number;
  profile_last_updated?: string;
  avatar_last_updated?: string;
  created_at: string;
  is_active: boolean;
}

export interface ProfileUpdateRequest {
  first_name?: string;
  last_name?: string;
  display_name?: string;
  bio?: string;
  current_position?: string;
  current_company?: string;
  years_of_experience?: number;
  education_level?: string;
  phone_number?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
}

export interface JobPreferencesRequest {
  preferred_locations?: string[];
  preferred_job_types?: string[];
  preferred_industries?: string[];
  skills?: string[];
  salary_expectations?: Record<string, any>;
  job_preferences?: Record<string, any>;
}

export interface NotificationPreferences {
  email_notifications: boolean;
  browser_notifications: boolean;
  scheduler_notifications: boolean;
  application_notifications: boolean;
  job_match_notifications: boolean;
  marketing_emails: boolean;
}

export interface PrivacySettings {
  profile_visibility: "public" | "private" | "contacts";
  show_email: boolean;
  show_phone: boolean;
  show_location: boolean;
  allow_recruiter_contact: boolean;
}

export interface AvatarUploadResponse {
  message: string;
  avatar_url: string;
  filename: string;
  file_size: number;
}

export interface ProfileCompletionResponse {
  completion_percentage: number;
  is_completed: boolean;
  suggestions: string[];
  last_updated?: string;
}

// =============================================================================
// PROFILE MANAGEMENT FUNCTIONS
// =============================================================================

/**
 * Get current user's complete profile information.
 * 
 * @returns Promise containing user profile data
 */
export const getProfile = async (): Promise<ProfileData> => {
  try {
    const response: AxiosResponse<ProfileData> = await axiosInstance.get("/profile/");
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to fetch profile information. Please try again.");
    }
  }
};

/**
 * Update user profile information.
 * 
 * @param profileData - Profile data to update
 * @returns Promise containing updated profile data
 */
export const updateProfile = async (profileData: ProfileUpdateRequest): Promise<ProfileData> => {
  try {
    const response: AxiosResponse<ProfileData> = await axiosInstance.patch(
      "/profile/update",
      profileData
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid profile data provided.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update profile. Please try again.");
    }
  }
};

/**
 * Upload user avatar/profile picture.
 * 
 * @param file - Image file to upload
 * @param onProgress - Optional progress callback
 * @returns Promise containing upload response
 */
export const uploadAvatar = async (
  file: File,
  onProgress?: (progress: number) => void
): Promise<AvatarUploadResponse> => {
  try {
    // Validate file type
    if (!file.type.startsWith("image/")) {
      throw new Error("Please select an image file (JPEG, PNG, or WebP).");
    }
    
    // Validate file size (5MB limit)
    if (file.size > 5 * 1024 * 1024) {
      throw new Error("File size must be less than 5MB.");
    }
    
    const formData = new FormData();
    formData.append("file", file);
    
    const response: AxiosResponse<AvatarUploadResponse> = await axiosInstance.post(
      "/profile/avatar",
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
        onUploadProgress: (progressEvent) => {
          if (onProgress && progressEvent.total) {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            onProgress(progress);
          }
        },
      }
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid image file.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.status === 413) {
      throw new Error("File too large. Maximum size is 5MB.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to upload avatar. Please try again.");
    }
  }
};

/**
 * Delete user's current avatar.
 * 
 * @returns Promise containing deletion confirmation
 */
export const deleteAvatar = async (): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.delete(
      "/profile/avatar"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      throw new Error("No avatar to delete.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to delete avatar. Please try again.");
    }
  }
};

/**
 * Update user's job search preferences.
 * 
 * @param preferences - Job preferences to update
 * @returns Promise containing update confirmation
 */
export const updateJobPreferences = async (
  preferences: JobPreferencesRequest
): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.patch(
      "/profile/job-preferences",
      preferences
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid job preferences data.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update job preferences. Please try again.");
    }
  }
};

/**
 * Update user's notification preferences.
 * 
 * @param preferences - Notification preferences to update
 * @returns Promise containing update confirmation
 */
export const updateNotificationPreferences = async (
  preferences: NotificationPreferences
): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.patch(
      "/profile/notifications",
      preferences
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update notification preferences. Please try again.");
    }
  }
};

/**
 * Update user's privacy settings.
 * 
 * @param settings - Privacy settings to update
 * @returns Promise containing update confirmation
 */
export const updatePrivacySettings = async (
  settings: PrivacySettings
): Promise<{ message: string }> => {
  try {
    const response: AxiosResponse<{ message: string }> = await axiosInstance.patch(
      "/profile/privacy",
      settings
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 400) {
      throw new Error(error.response.data.detail || "Invalid privacy settings.");
    } else if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to update privacy settings. Please try again.");
    }
  }
};

/**
 * Get profile completion status and suggestions.
 * 
 * @returns Promise containing completion data
 */
export const getProfileCompletion = async (): Promise<ProfileCompletionResponse> => {
  try {
    const response: AxiosResponse<ProfileCompletionResponse> = await axiosInstance.get(
      "/profile/completion"
    );
    
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 401) {
      throw new Error("Authentication required. Please log in again.");
    } else if (error.response?.data?.detail) {
      throw new Error(error.response.data.detail);
    } else {
      throw new Error("Failed to get profile completion status. Please try again.");
    }
  }
};

// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

/**
 * Get initials from user's name for avatar fallback.
 * 
 * @param profile - User profile data
 * @returns User's initials (max 2 characters)
 */
export const getUserInitials = (profile: ProfileData): string => {
  if (profile.first_name && profile.last_name) {
    return `${profile.first_name[0]}${profile.last_name[0]}`.toUpperCase();
  } else if (profile.display_name) {
    const names = profile.display_name.split(" ");
    if (names.length >= 2) {
      return `${names[0][0]}${names[1][0]}`.toUpperCase();
    } else {
      return names[0].slice(0, 2).toUpperCase();
    }
  } else if (profile.full_name) {
    const names = profile.full_name.split(" ");
    if (names.length >= 2) {
      return `${names[0][0]}${names[1][0]}`.toUpperCase();
    } else {
      return names[0].slice(0, 2).toUpperCase();
    }
  } else {
    return profile.email.slice(0, 2).toUpperCase();
  }
};

/**
 * Get avatar URL with fallback options.
 * 
 * @param profile - User profile data
 * @param size - Avatar size (default: 150)
 * @returns Avatar URL or fallback
 */
export const getAvatarUrl = (profile: ProfileData, size: number = 150): string => {
  if (profile.avatar_url) {
    return profile.avatar_url;
  }
  
  // Fallback to Gravatar
  const emailHash = btoa(profile.email.toLowerCase()).replace(/[^a-zA-Z0-9]/g, '');
  return `https://www.gravatar.com/avatar/${emailHash}?s=${size}&d=identicon`;
};

/**
 * Get completion color based on percentage.
 * 
 * @param percentage - Completion percentage
 * @returns Color class for UI display
 */
export const getCompletionColor = (percentage: number): string => {
  if (percentage >= 80) return "#10b981"; // green
  if (percentage >= 60) return "#f59e0b"; // amber
  if (percentage >= 40) return "#ef4444"; // red
  return "#6b7280"; // gray
};

/**
 * Validate profile URLs.
 * 
 * @param url - URL to validate
 * @returns Validated URL with protocol
 */
export const validateProfileUrl = (url: string): string => {
  if (!url) return "";
  
  // Add https:// if no protocol specified
  if (!url.startsWith("http://") && !url.startsWith("https://")) {
    return `https://${url}`;
  }
  
  return url;
};

/**
 * Format years of experience for display.
 * 
 * @param years - Years of experience
 * @returns Formatted string
 */
export const formatExperience = (years?: number): string => {
  if (!years) return "Not specified";
  
  if (years === 1) return "1 year";
  if (years < 1) return "Less than 1 year";
  
  return `${years} years`;
};

/**
 * Get education level display name.
 * 
 * @param level - Education level
 * @returns Display name
 */
export const getEducationDisplayName = (level?: string): string => {
  if (!level) return "Not specified";
  
  const levelMap: Record<string, string> = {
    "high_school": "High School",
    "associate": "Associate Degree",
    "bachelor": "Bachelor's Degree",
    "master": "Master's Degree",
    "phd": "PhD",
    "other": "Other"
  };
  
  return levelMap[level] || level;
};

/**
 * Validate image file for avatar upload.
 * 
 * @param file - File to validate
 * @returns Validation result
 */
export const validateAvatarFile = (file: File): { valid: boolean; error?: string } => {
  // Check file type
  if (!file.type.startsWith("image/")) {
    return { valid: false, error: "Please select an image file" };
  }
  
  // Check supported formats
  const supportedTypes = ["image/jpeg", "image/png", "image/webp"];
  if (!supportedTypes.includes(file.type)) {
    return { valid: false, error: "Supported formats: JPEG, PNG, WebP" };
  }
  
  // Check file size (5MB limit)
  if (file.size > 5 * 1024 * 1024) {
    return { valid: false, error: "File must be less than 5MB" };
  }
  
  return { valid: true };
};

/**
 * Get profile completion suggestions based on missing fields.
 * 
 * @param profile - User profile data
 * @returns Array of suggestions
 */
export const getProfileSuggestions = (profile: ProfileData): string[] => {
  const suggestions: string[] = [];
  
  if (!profile.first_name) suggestions.push("Add your first name");
  if (!profile.last_name) suggestions.push("Add your last name");
  if (!profile.bio) suggestions.push("Write a professional bio");
  if (!profile.avatar_url) suggestions.push("Upload a profile picture");
  if (!profile.current_position) suggestions.push("Add your current position");
  if (!profile.skills.length) suggestions.push("List your skills");
  if (!profile.preferred_locations.length) suggestions.push("Set preferred job locations");
  if (!profile.linkedin_url) suggestions.push("Add your LinkedIn profile");
  if (!profile.phone_number) suggestions.push("Add your phone number");
  if (!profile.portfolio_url) suggestions.push("Add your portfolio URL");
  
  return suggestions.slice(0, 3); // Return top 3 suggestions
};

// Export all functions and types
export type {
  ProfileData,
  ProfileUpdateRequest,
  JobPreferencesRequest,
  NotificationPreferences,
  PrivacySettings,
  AvatarUploadResponse,
  ProfileCompletionResponse
};

export {
  getProfile,
  updateProfile,
  uploadAvatar,
  deleteAvatar,
  updateJobPreferences,
  updateNotificationPreferences,
  updatePrivacySettings,
  getProfileCompletion,
  getUserInitials,
  getAvatarUrl,
  getCompletionColor,
  validateProfileUrl,
  formatExperience,
  getEducationDisplayName,
  validateAvatarFile,
  getProfileSuggestions
}; 