/**
 * Environment Configuration for JobGenie Frontend
 * Centralized management of all environment variables and feature flags
 */

// Type definitions for environment configuration
export interface EnvironmentConfig {
  // Application settings
  appName: string;
  appVersion: string;
  environment: string;
  debug: boolean;

  // API endpoints (REQUIRED - NO FALLBACKS)
  apiBaseUrl: string;
  wsUrl: string;

  // Feature flags
  features: {
    darkMode: boolean;
    analytics: boolean;
    aiFeatures: boolean;
    debug: boolean;
  };

  // Firebase configuration (all optional for graceful degradation)
  firebase: {
    apiKey: string;
    authDomain: string;
    databaseURL: string;
    projectId: string;
    storageBucket: string;
    messagingSenderId: string;
    appId: string;
    measurementId: string;
  };

  // Development settings
  development: {
    enableMocks: boolean;
    logLevel: string;
    showDevTools: boolean;
  };
}

// Safe environment variable access with fallbacks
const getEnvVar = (key: string, fallback: string = ''): string => {
  try {
    return import.meta.env[key] || fallback;
  } catch {
    return fallback;
  }
};

// Validate required environment variables
const validateRequiredEnvVars = (): void => {
  const required = [
    'VITE_API_BASE_URL',
    'VITE_WS_URL',
    'VITE_APP_NAME',
  ];

  const missing = required.filter(key => !getEnvVar(key));
  
  if (missing.length > 0) {
    console.warn(
      `Missing required environment variables: ${missing.join(', ')}\n` +
      'Using fallback values. Please check your .env file.'
    );
  }
};

// Environment configuration object
const createEnvironmentConfig = (): EnvironmentConfig => {
  // Validate required variables first
  validateRequiredEnvVars();

  return {
    // Application settings
    appName: getEnvVar('VITE_APP_NAME', 'JobGenie'),
    appVersion: getEnvVar('VITE_APP_VERSION', '1.0.0'),
    environment: getEnvVar('VITE_ENVIRONMENT', 'development'),
    debug: getEnvVar('VITE_DEBUG', 'false') === 'true',

    // API endpoints (with fallbacks for development)
    apiBaseUrl: getEnvVar('VITE_API_BASE_URL', 'http://localhost:8000/api/v1'),
    wsUrl: getEnvVar('VITE_WS_URL', 'ws://localhost:8000/ws'),

    // Feature flags
    features: {
      darkMode: getEnvVar('VITE_ENABLE_DARK_MODE', 'true') === 'true',
      analytics: getEnvVar('VITE_ENABLE_ANALYTICS', 'false') === 'true',
      aiFeatures: getEnvVar('VITE_ENABLE_AI_FEATURES', 'true') === 'true',
      debug: getEnvVar('VITE_DEBUG', 'false') === 'true',
    },

    // Firebase configuration (optional)
    firebase: {
      apiKey: getEnvVar('VITE_FIREBASE_API_KEY', ''),
      authDomain: getEnvVar('VITE_FIREBASE_AUTH_DOMAIN', ''),
      databaseURL: getEnvVar('VITE_FIREBASE_DATABASE_URL', ''),
      projectId: getEnvVar('VITE_FIREBASE_PROJECT_ID', ''),
      storageBucket: getEnvVar('VITE_FIREBASE_STORAGE_BUCKET', ''),
      messagingSenderId: getEnvVar('VITE_FIREBASE_MESSAGING_SENDER_ID', ''),
      appId: getEnvVar('VITE_FIREBASE_APP_ID', ''),
      measurementId: getEnvVar('VITE_FIREBASE_MEASUREMENT_ID', ''),
    },

    // Development settings
    development: {
      enableMocks: getEnvVar('VITE_ENABLE_MOCKS', 'false') === 'true',
      logLevel: getEnvVar('VITE_LOG_LEVEL', 'info'),
      showDevTools: getEnvVar('VITE_SHOW_DEV_TOOLS', 'false') === 'true',
    },
  };
};

// Create and export the configuration
const environmentConfig = createEnvironmentConfig();

// Development logging
if (environmentConfig.debug) {
  console.group('🔧 Environment Configuration Loaded');
  console.log('Environment:', environmentConfig.environment);
  console.log('API Base URL:', environmentConfig.apiBaseUrl);
  console.log('WebSocket URL:', environmentConfig.wsUrl);
  console.log('Features:', environmentConfig.features);
  console.log('Firebase Configured:', !!environmentConfig.firebase.apiKey);
  console.groupEnd();
}

export default environmentConfig; 