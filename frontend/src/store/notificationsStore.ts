/**
 * Notifications Store for JobGenie Real-time Features.
 * 
 * Manages real-time notifications, user presence, and system events
 * with Firebase integration, offline support, and comprehensive
 * state management using Zustand.
 */

import { create } from "zustand";
import { subscribeWithSelector } from "zustand/middleware";
import { immer } from "zustand/middleware/immer";

// Notification types and interfaces
export interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  message: string;
  timestamp: number;
  userId?: string;
  metadata?: Record<string, any>;
  isRead: boolean;
  priority: NotificationPriority;
  category: NotificationCategory;
  actions?: NotificationAction[];
  expiresAt?: number;
}

export type NotificationType = 
  | "info" 
  | "success" 
  | "warning" 
  | "error" 
  | "system" 
  | "user_activity" 
  | "job_match" 
  | "resume_processed"
  | "cover_letter_generated"
  | "insights_ready"
  | "admin_alert";

export type NotificationPriority = "low" | "normal" | "high" | "urgent";

export type NotificationCategory = 
  | "system" 
  | "user" 
  | "job" 
  | "ai" 
  | "admin" 
  | "security";

export interface NotificationAction {
  id: string;
  label: string;
  action: string;
  variant?: "default" | "destructive" | "outline";
}

// User presence interface
export interface UserPresence {
  userId: string;
  email?: string;
  fullName?: string;
  status: PresenceStatus;
  lastSeen: number;
  currentPage?: string;
  metadata?: {
    browser?: string;
    os?: string;
    location?: string;
    resumeId?: string;
    sessionId?: string;
  };
}

export type PresenceStatus = "online" | "away" | "busy" | "offline";

// Activity tracking
export interface UserActivity {
  id: string;
  userId: string;
  action: string;
  details: string;
  timestamp: number;
  metadata?: Record<string, any>;
  category: ActivityCategory;
}

export type ActivityCategory = 
  | "auth" 
  | "resume" 
  | "job" 
  | "ai" 
  | "admin" 
  | "system";

// Connection state
export interface ConnectionStatus {
  isConnected: boolean;
  isFirebaseAvailable: boolean;
  lastConnectedAt: Date | null;
  reconnectAttempts: number;
  error: string | null;
}

// Store interface
interface NotificationsStore {
  // Notifications state
  notifications: Notification[];
  unreadCount: number;
  totalCount: number;
  isLoading: boolean;
  error: string | null;
  
  // User presence state
  onlineUsers: Map<string, UserPresence>;
  totalOnlineCount: number;
  currentUser: UserPresence | null;
  
  // Activity state
  recentActivity: UserActivity[];
  activityCount: number;
  
  // Connection state
  connectionStatus: ConnectionStatus;
  
  // Filters and preferences
  filters: {
    types: NotificationType[];
    priorities: NotificationPriority[];
    categories: NotificationCategory[];
    showRead: boolean;
    timeRange: number; // hours
  };
  
  // Notification actions
  addNotification: (notification: Omit<Notification, 'id' | 'timestamp' | 'isRead'>) => void;
  removeNotification: (id: string) => void;
  markAsRead: (id: string) => void;
  markAllAsRead: () => void;
  clearNotifications: (olderThan?: number) => void;
  
  // Presence actions
  setUserPresence: (userId: string, presence: Partial<UserPresence>) => void;
  removeUserPresence: (userId: string) => void;
  updateCurrentUser: (presence: Partial<UserPresence>) => void;
  setOnlineUsers: (users: UserPresence[]) => void;
  
  // Activity actions
  addActivity: (activity: Omit<UserActivity, 'id' | 'timestamp'>) => void;
  setRecentActivity: (activities: UserActivity[]) => void;
  clearOldActivity: (olderThan: number) => void;
  
  // Connection actions
  setConnectionStatus: (status: Partial<ConnectionStatus>) => void;
  
  // Filter actions
  setFilters: (filters: Partial<NotificationsStore['filters']>) => void;
  getFilteredNotifications: () => Notification[];
  
  // Utility actions
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

// Initial state
const initialState = {
  notifications: [],
  unreadCount: 0,
  totalCount: 0,
  isLoading: false,
  error: null,
  onlineUsers: new Map(),
  totalOnlineCount: 0,
  currentUser: null,
  recentActivity: [],
  activityCount: 0,
  connectionStatus: {
    isConnected: false,
    isFirebaseAvailable: false,
    lastConnectedAt: null,
    reconnectAttempts: 0,
    error: null,
  },
  filters: {
    types: [] as NotificationType[],
    priorities: [] as NotificationPriority[],
    categories: [] as NotificationCategory[],
    showRead: true,
    timeRange: 24, // Last 24 hours
  },
};

// Create the store with middleware
export const useNotificationsStore = create<NotificationsStore>()(
  subscribeWithSelector(
    immer((set, get) => ({
      ...initialState,

      // Notification actions
      addNotification: (notification) => set((state) => {
        const newNotification: Notification = {
          id: `notif_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
          timestamp: Date.now(),
          isRead: false,
          ...notification,
        };
        
        state.notifications.unshift(newNotification);
        
        // Limit notifications to prevent memory issues
        if (state.notifications.length > 1000) {
          state.notifications = state.notifications.slice(0, 1000);
        }
        
        // Update counts
        state.totalCount = state.notifications.length;
        state.unreadCount = state.notifications.filter(n => !n.isRead).length;
      }),

      removeNotification: (id) => set((state) => {
        const index = state.notifications.findIndex(n => n.id === id);
        if (index !== -1) {
          state.notifications.splice(index, 1);
          state.totalCount = state.notifications.length;
          state.unreadCount = state.notifications.filter(n => !n.isRead).length;
        }
      }),

      markAsRead: (id) => set((state) => {
        const notification = state.notifications.find(n => n.id === id);
        if (notification && !notification.isRead) {
          notification.isRead = true;
          state.unreadCount = state.notifications.filter(n => !n.isRead).length;
        }
      }),

      markAllAsRead: () => set((state) => {
        state.notifications.forEach(n => n.isRead = true);
        state.unreadCount = 0;
      }),

      clearNotifications: (olderThan) => set((state) => {
        const cutoffTime = olderThan || (Date.now() - 7 * 24 * 60 * 60 * 1000); // 7 days default
        state.notifications = state.notifications.filter(n => n.timestamp > cutoffTime);
        state.totalCount = state.notifications.length;
        state.unreadCount = state.notifications.filter(n => !n.isRead).length;
      }),

      // Presence actions
      setUserPresence: (userId, presence) => set((state) => {
        const existingPresence = state.onlineUsers.get(userId);
        const updatedPresence: UserPresence = {
          userId,
          status: "online",
          lastSeen: Date.now(),
          ...existingPresence,
          ...presence,
        };
        
        state.onlineUsers.set(userId, updatedPresence);
        state.totalOnlineCount = state.onlineUsers.size;
      }),

      removeUserPresence: (userId) => set((state) => {
        state.onlineUsers.delete(userId);
        state.totalOnlineCount = state.onlineUsers.size;
      }),

      updateCurrentUser: (presence) => set((state) => {
        if (state.currentUser) {
          state.currentUser = { ...state.currentUser, ...presence };
        }
      }),

      setOnlineUsers: (users) => set((state) => {
        state.onlineUsers.clear();
        users.forEach(user => {
          state.onlineUsers.set(user.userId, user);
        });
        state.totalOnlineCount = state.onlineUsers.size;
      }),

      // Activity actions
      addActivity: (activity) => set((state) => {
        const newActivity: UserActivity = {
          id: `activity_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
          timestamp: Date.now(),
          ...activity,
        };
        
        state.recentActivity.unshift(newActivity);
        
        // Limit activity items
        if (state.recentActivity.length > 500) {
          state.recentActivity = state.recentActivity.slice(0, 500);
        }
        
        state.activityCount = state.recentActivity.length;
      }),

      setRecentActivity: (activities) => set((state) => {
        state.recentActivity = activities;
        state.activityCount = activities.length;
      }),

      clearOldActivity: (olderThan) => set((state) => {
        state.recentActivity = state.recentActivity.filter(a => a.timestamp > olderThan);
        state.activityCount = state.recentActivity.length;
      }),

      // Connection actions
      setConnectionStatus: (status) => set((state) => {
        state.connectionStatus = { ...state.connectionStatus, ...status };
      }),

      // Filter actions
      setFilters: (filters) => set((state) => {
        state.filters = { ...state.filters, ...filters };
      }),

      getFilteredNotifications: () => {
        const state = get();
        let filtered = state.notifications;
        
        // Filter by read status
        if (!state.filters.showRead) {
          filtered = filtered.filter(n => !n.isRead);
        }
        
        // Filter by types
        if (state.filters.types.length > 0) {
          filtered = filtered.filter(n => state.filters.types.includes(n.type));
        }
        
        // Filter by priorities
        if (state.filters.priorities.length > 0) {
          filtered = filtered.filter(n => state.filters.priorities.includes(n.priority));
        }
        
        // Filter by categories
        if (state.filters.categories.length > 0) {
          filtered = filtered.filter(n => state.filters.categories.includes(n.category));
        }
        
        // Filter by time range
        const timeLimit = Date.now() - (state.filters.timeRange * 60 * 60 * 1000);
        filtered = filtered.filter(n => n.timestamp > timeLimit);
        
        return filtered;
      },

      // Utility actions
      setLoading: (loading) => set((state) => {
        state.isLoading = loading;
      }),

      setError: (error) => set((state) => {
        state.error = error;
      }),

      reset: () => set(() => ({
        ...initialState,
        onlineUsers: new Map(),
      })),
    }))
  )
);

// Selectors
export const useNotifications = () => useNotificationsStore(state => state.notifications);
export const useUnreadCount = () => useNotificationsStore(state => state.unreadCount);
export const useOnlineUsers = () => useNotificationsStore(state => Array.from(state.onlineUsers.values()));
export const useTotalOnlineCount = () => useNotificationsStore(state => state.totalOnlineCount);
export const useRecentActivity = () => useNotificationsStore(state => state.recentActivity);
export const useConnectionStatus = () => useNotificationsStore(state => state.connectionStatus);
export const useNotificationFilters = () => useNotificationsStore(state => state.filters);

// Helper functions
export const createNotification = (
  type: NotificationType,
  title: string,
  message: string,
  options?: Partial<Omit<Notification, 'id' | 'type' | 'title' | 'message' | 'timestamp' | 'isRead'>>
): Omit<Notification, 'id' | 'timestamp' | 'isRead'> => {
  return {
    type,
    title,
    message,
    priority: "normal",
    category: "system",
    ...options,
  };
};

export const createSystemNotification = (
  title: string,
  message: string,
  priority: NotificationPriority = "normal"
): Omit<Notification, 'id' | 'timestamp' | 'isRead'> => {
  return createNotification("system", title, message, {
    priority,
    category: "system",
  });
};

export const createUserActivityNotification = (
  userId: string,
  action: string,
  details: string
): Omit<Notification, 'id' | 'timestamp' | 'isRead'> => {
  return createNotification("user_activity", "User Activity", `${action}: ${details}`, {
    userId,
    category: "user",
    priority: "low",
  });
};

export const createJobMatchNotification = (
  userId: string,
  jobTitle: string,
  company: string,
  matchScore: number
): Omit<Notification, 'id' | 'timestamp' | 'isRead'> => {
  return createNotification(
    "job_match",
    "New Job Match Found",
    `${matchScore}% match for ${jobTitle} at ${company}`,
    {
      userId,
      category: "job",
      priority: matchScore > 85 ? "high" : "normal",
      metadata: { jobTitle, company, matchScore },
      actions: [
        { id: "view", label: "View Job", action: "view_job" },
        { id: "apply", label: "Quick Apply", action: "quick_apply" },
      ],
    }
  );
};

// Export types for external use
export type {
  NotificationsStore,
  NotificationType,
  NotificationPriority,
  NotificationCategory,
  NotificationAction,
  UserPresence,
  PresenceStatus,
  UserActivity,
  ActivityCategory,
  ConnectionStatus,
}; 