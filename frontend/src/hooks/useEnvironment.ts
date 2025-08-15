import { useMemo } from 'react';
import environmentConfig from '@/config/environment';

export interface EnvironmentFeatures {
  darkMode: boolean;
  analytics: boolean;
  aiFeatures: boolean;
  notifications: boolean;
  pwa: boolean;
}

export interface EnvironmentSettings {
  defaultTheme: string;
  brandColor: string;
  maxFileSize: number;
}

export interface EnvironmentDebug {
  logLevel: string;
  googleAnalyticsId: string;
  sentryDsn: string;
  intercomAppId: string;
}

export const useEnvironment = () => {
  const config = useMemo(() => {
    return {
      // Core configuration
      appName: environmentConfig.appName,
      appVersion: environmentConfig.appVersion,
      environment: environmentConfig.environment,
      debug: environmentConfig.debug,

      // API endpoints
      apiBaseUrl: environmentConfig.apiBaseUrl,
      wsUrl: environmentConfig.wsUrl,

      // Feature flags
      features: {
        darkMode: environmentConfig.features.darkMode,
        analytics: environmentConfig.features.analytics,
        aiFeatures: environmentConfig.features.aiFeatures,
        notifications: true, // Default to true
        pwa: false, // Default to false
      } as EnvironmentFeatures,

      // Settings
      settings: {
        defaultTheme: 'light',
        brandColor: '#3B82F6',
        maxFileSize: 10 * 1024 * 1024, // 10MB
      } as EnvironmentSettings,

      // Debug configuration
      debug: {
        logLevel: environmentConfig.development.logLevel,
        googleAnalyticsId: '',
        sentryDsn: '',
        intercomAppId: '',
      } as EnvironmentDebug,

      // Firebase
      firebase: environmentConfig.firebase,
    };
  }, []);

  return config;
};

// Hook for feature flags
export const useFeatureFlags = () => {
  const { features } = useEnvironment();
  
  return {
    isDarkModeEnabled: features.darkMode,
    isAnalyticsEnabled: features.analytics,
    areAIFeaturesEnabled: features.aiFeatures,
    areNotificationsEnabled: features.notifications,
    isPWAEnabled: features.pwa,
    
    // Helper function to check if a feature is enabled
    isFeatureEnabled: (featureName: keyof typeof features) => {
      return features[featureName];
    },
  };
};

// Hook for development utilities
export const useDevelopmentUtils = () => {
  const { debug, logLevel, isDevelopment } = useEnvironment();
  
  return {
    debug,
    logLevel,
    isDevelopment,
    
    // Development logger
    log: (message: string, data?: any) => {
      if (debug || isDevelopment) {
        console.log(`[${new Date().toISOString()}] ${message}`, data);
      }
    },
    
    // Development error logger
    error: (message: string, error?: any) => {
      if (debug || isDevelopment) {
        console.error(`[${new Date().toISOString()}] ERROR: ${message}`, error);
      }
    },
    
    // Development warning logger
    warn: (message: string, data?: any) => {
      if (debug || isDevelopment) {
        console.warn(`[${new Date().toISOString()}] WARNING: ${message}`, data);
      }
    },
  };
};

export default useEnvironment; 