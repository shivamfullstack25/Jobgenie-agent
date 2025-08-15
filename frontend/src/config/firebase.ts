import { initializeApp, FirebaseApp } from 'firebase/app';
import { getAuth, Auth } from 'firebase/auth';
import { getFirestore, Firestore } from 'firebase/firestore';
import { getMessaging, Messaging, isSupported } from 'firebase/messaging';
import { getAnalytics, Analytics } from 'firebase/analytics';
import config from './environment';

// Firebase configuration from environment variables
const firebaseConfig = {
  apiKey: config.firebase.apiKey,
  authDomain: config.firebase.authDomain,
  projectId: config.firebase.projectId,
  storageBucket: config.firebase.storageBucket,
  messagingSenderId: config.firebase.messagingSenderId,
  appId: config.firebase.appId,
  measurementId: config.firebase.measurementId,
};

// Validate Firebase configuration
const isFirebaseConfigured = () => {
  return !!(
    firebaseConfig.apiKey &&
    firebaseConfig.authDomain &&
    firebaseConfig.projectId &&
    firebaseConfig.storageBucket &&
    firebaseConfig.messagingSenderId &&
    firebaseConfig.appId
  );
};

// Initialize Firebase app
let app: FirebaseApp | null = null;
let auth: Auth | null = null;
let db: Firestore | null = null;
let messaging: Messaging | null = null;
let analytics: Analytics | null = null;

if (isFirebaseConfigured()) {
  try {
    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
    db = getFirestore(app);
    
    // Initialize messaging for push notifications (if supported)
    if (config.enableNotifications) {
      isSupported().then((supported) => {
        if (supported && app) {
          messaging = getMessaging(app);
        }
      });
    }
    
    // Initialize analytics (if enabled and available)
    if (config.enableAnalytics && config.firebase.measurementId) {
      analytics = getAnalytics(app);
    }
    
    if (config.debug) {
      console.log('🔥 Firebase initialized successfully');
    }
  } catch (error) {
    console.error('❌ Firebase initialization error:', error);
  }
} else {
  if (config.debug) {
    console.warn('⚠️ Firebase not configured - some features may be unavailable');
  }
}

// Export Firebase services
export { app, auth, db, messaging, analytics };

// Export configuration status
export const isFirebaseEnabled = isFirebaseConfigured();

// Firebase service helpers
export const FirebaseService = {
  isEnabled: isFirebaseEnabled,
  
  getAuth: () => {
    if (!auth) {
      throw new Error('Firebase Auth not initialized');
    }
    return auth;
  },
  
  getFirestore: () => {
    if (!db) {
      throw new Error('Firebase Firestore not initialized');
    }
    return db;
  },
  
  getMessaging: () => {
    if (!messaging) {
      throw new Error('Firebase Messaging not initialized or not supported');
    }
    return messaging;
  },
  
  getAnalytics: () => {
    if (!analytics) {
      throw new Error('Firebase Analytics not initialized');
    }
    return analytics;
  },
};

export default FirebaseService; 