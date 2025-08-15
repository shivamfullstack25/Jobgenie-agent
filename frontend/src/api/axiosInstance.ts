import axios, { AxiosResponse, AxiosError } from 'axios';
import config from '../config/environment';

// Create axios instance with environment-based configuration
const api = axios.create({
  baseURL: config.apiBaseUrl,
  timeout: 30000, // 30 seconds
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (requestConfig) => {
    // Add authorization token if available
    const token = localStorage.getItem('access_token');
    if (token) {
      requestConfig.headers.Authorization = `Bearer ${token}`;
    }
    
    // Add request ID for debugging
    if (config.debug) {
      requestConfig.headers['X-Request-ID'] = Math.random().toString(36).substring(7);
    }
    
    // Log request in development
    if (config.debug) {
      console.log('🚀 API Request:', {
        method: requestConfig.method?.toUpperCase(),
        url: requestConfig.url,
        baseURL: requestConfig.baseURL,
        headers: requestConfig.headers,
      });
    }
    
    return requestConfig;
  },
  (error) => {
    if (config.debug) {
      console.error('❌ Request Error:', error);
    }
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response: AxiosResponse) => {
    // Log successful responses in development
    if (config.debug) {
      console.log('✅ API Response:', {
        status: response.status,
        url: response.config.url,
        data: response.data,
      });
    }
    
    return response;
  },
  (error: AxiosError) => {
    // Log errors
    if (config.debug || config.logLevel === 'debug') {
      console.error('❌ API Error:', {
        status: error.response?.status,
        url: error.config?.url,
        message: error.message,
        data: error.response?.data,
      });
    }
    
    // Handle specific error cases
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      
      // Redirect to login if not already there
      if (!window.location.pathname.includes('/login')) {
        window.location.href = '/login';
      }
    }
    
    return Promise.reject(error);
  }
);

// WebSocket URL for real-time features
export const WS_URL = config.wsUrl;

// API endpoints configuration
export const API_ENDPOINTS = {
  auth: {
    login: '/auth/login',
    register: '/auth/register',
    refresh: '/auth/refresh',
    logout: '/auth/logout',
    profile: '/auth/profile',
  },
  resume: {
    upload: '/resume/upload',
    parse: (id: string) => `/resume/${id}/parse`,
    analysis: (id: string) => `/resume/${id}/analysis`,
    optimize: '/resume/optimize',
    delete: (id: string) => `/resume/${id}`,
  },
  insights: {
    generate: '/insights/generate',
    history: '/insights/history',
  },
  jobs: {
    search: '/jobs/search',
    saved: '/jobs/saved',
    save: (id: string) => `/jobs/${id}/save`,
    apply: (id: string) => `/jobs/${id}/apply`,
    applications: '/jobs/applications',
  },
  coverLetter: {
    generate: '/cover-letter/generate',
    history: '/cover-letter/history',
  },
  chat: {
    message: '/chat/message',
    history: '/chat/history',
  },
  agent: {
    health: '/agent/health',
  },
  health: '/health',
};

export default api; 