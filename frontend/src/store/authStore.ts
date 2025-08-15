import { create } from "zustand";
import { persist } from "zustand/middleware";
import { User } from "@/api/authApi";

interface AuthState {
  // Auth state
  token: string | null;
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  
  // Actions
  setAuth: (token: string, user: User) => void;
  setToken: (token: string | null) => void;
  setUser: (user: User | null) => void;
  clearAuth: () => void;
  setLoading: (loading: boolean) => void;
  
  // Getters
  isAdmin: () => boolean;
  isActive: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      // Initial state
      token: null,
      user: null,
      isAuthenticated: false,
      isLoading: false,
      
      // Actions
      setAuth: (token: string, user: User) => {
        set({
          token,
          user,
          isAuthenticated: true,
          isLoading: false,
        });
      },
      
      setToken: (token: string | null) => {
        if (token) {
          set({ token, isAuthenticated: true });
        } else {
          set({ 
            token: null, 
            user: null, 
            isAuthenticated: false 
          });
        }
      },
      
      setUser: (user: User | null) => {
        set({ user });
      },
      
      clearAuth: () => {
        set({
          token: null,
          user: null,
          isAuthenticated: false,
          isLoading: false,
        });
      },
      
      setLoading: (loading: boolean) => {
        set({ isLoading: loading });
      },
      
      // Getters
      isAdmin: () => {
        const state = get();
        return state.user?.is_admin ?? false;
      },
      
      isActive: () => {
        const state = get();
        return state.user?.is_active ?? false;
      },
    }),
    {
      name: "jobgenie-auth", // Storage key
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
      onRehydrateStorage: () => (state) => {
        // Validate token on hydration
        if (state?.token) {
          // Set loading to false after hydration
          state.isLoading = false;
          
          // Check if token format is valid
          try {
            const parts = state.token.split(".");
            if (parts.length !== 3) {
              state.clearAuth();
              return;
            }
            
            // Check if token is expired
            const payload = JSON.parse(atob(parts[1]));
            const currentTime = Math.floor(Date.now() / 1000);
            
            if (payload.exp && payload.exp < currentTime) {
              state.clearAuth();
              return;
            }
          } catch (error) {
            // Invalid token format
            state.clearAuth();
          }
        }
      },
    }
  )
);

// Selectors for easier access
export const useAuth = () => {
  const store = useAuthStore();
  return {
    token: store.token,
    user: store.user,
    isAuthenticated: store.isAuthenticated,
    isLoading: store.isLoading,
    isAdmin: store.isAdmin(),
    isActive: store.isActive(),
  };
};

export const useAuthActions = () => {
  const store = useAuthStore();
  return {
    setAuth: store.setAuth,
    setToken: store.setToken,
    setUser: store.setUser,
    clearAuth: store.clearAuth,
    setLoading: store.setLoading,
  };
};

// Helper hooks
export const useIsAuthenticated = () => useAuthStore((state) => state.isAuthenticated);
export const useIsAdmin = () => useAuthStore((state) => state.isAdmin());
export const useCurrentUser = () => useAuthStore((state) => state.user);
export const useAuthToken = () => useAuthStore((state) => state.token);

export default useAuthStore; 