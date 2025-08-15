import '@testing-library/jest-dom'

// Mock environment variables for tests
// These should match the structure in .env.example files
Object.defineProperty(import.meta, 'env', {
  value: {
    // Application settings
    VITE_APP_NAME: 'JobGenie',
    VITE_APP_VERSION: '1.0.0',
    VITE_ENVIRONMENT: 'test',
    
    // API endpoints
    VITE_API_BASE_URL: 'http://localhost:8000/api/v1',
    VITE_WS_URL: 'ws://localhost:8000/ws',
    
    // Feature flags
    VITE_DEBUG: 'true',
    VITE_ENABLE_DARK_MODE: 'true',
    VITE_ENABLE_AI_FEATURES: 'true',
    VITE_ENABLE_ANALYTICS: 'false',
    VITE_ENABLE_MOCKS: 'true',
    
    // Firebase (empty for tests)
    VITE_FIREBASE_API_KEY: '',
    VITE_FIREBASE_AUTH_DOMAIN: '',
    VITE_FIREBASE_PROJECT_ID: '',
    VITE_FIREBASE_STORAGE_BUCKET: '',
    VITE_FIREBASE_MESSAGING_SENDER_ID: '',
    VITE_FIREBASE_APP_ID: '',
    VITE_FIREBASE_MEASUREMENT_ID: '',
    
    // Development settings
    VITE_LOG_LEVEL: 'debug',
    VITE_SHOW_DEV_TOOLS: 'true',
  },
  writable: true,
})

// Mock IntersectionObserver
global.IntersectionObserver = class IntersectionObserver {
  constructor() {}
  disconnect() {}
  observe() {}
  unobserve() {}
}

// Mock ResizeObserver
global.ResizeObserver = class ResizeObserver {
  constructor() {}
  disconnect() {}
  observe() {}
  unobserve() {}
}

// Mock matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => {},
  }),
}) 