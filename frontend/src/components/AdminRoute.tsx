/**
 * Admin Route Protection Component for JobGenie.
 * 
 * Provides role-based access control specifically for admin routes with
 * JWT token validation, admin role checking, and proper error handling.
 */

import React, { useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "@/store/authStore";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertCircle, Shield, Lock, UserX, RefreshCw } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";

interface AdminRouteProps {
  children: React.ReactNode;
  fallbackPath?: string;
}

export const AdminRoute: React.FC<AdminRouteProps> = ({
  children,
  fallbackPath = "/login",
}) => {
  const { token, user, isLoading, checkAuthStatus } = useAuthStore();
  const location = useLocation();
  const [isInitializing, setIsInitializing] = useState(true);
  const [adminCheckComplete, setAdminCheckComplete] = useState(false);

  /**
   * Initialize authentication and admin role check
   */
  useEffect(() => {
    const initializeAdminAuth = async () => {
      try {
        // If we have a token but no user data, validate the token
        if (token && !user) {
          await checkAuthStatus();
        }
        setAdminCheckComplete(true);
      } catch (error) {
        console.error("Admin authentication check failed:", error);
        setAdminCheckComplete(true);
      } finally {
        setIsInitializing(false);
      }
    };

    initializeAdminAuth();
  }, [token, user, checkAuthStatus]);

  /**
   * Decode JWT token to check admin role (client-side validation)
   * Note: This is for UX only, server-side validation is the source of truth
   */
  const isTokenAdmin = (): boolean => {
    if (!token) return false;
    
    try {
      // Simple JWT payload extraction (not cryptographically verified)
      const base64Url = token.split('.')[1];
      if (!base64Url) return false;
      
      const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
      const jsonPayload = decodeURIComponent(
        atob(base64)
          .split('')
          .map(c => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
          .join('')
      );
      
      const payload = JSON.parse(jsonPayload);
      return payload.is_admin === true;
    } catch (error) {
      console.warn("Failed to decode JWT token for admin check:", error);
      return false;
    }
  };

  /**
   * Check if user has admin privileges
   */
  const hasAdminAccess = (): boolean => {
    // Primary check: user object from API
    if (user?.is_admin === true) return true;
    
    // Fallback check: JWT token payload (for initial load)
    if (!user && token) {
      return isTokenAdmin();
    }
    
    return false;
  };

  // Show loading state while initializing
  if (isInitializing || isLoading || !adminCheckComplete) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Card className="w-full max-w-md mx-4">
          <CardContent className="py-8">
            <div className="text-center space-y-4">
              <div className="space-y-2">
                <Skeleton className="h-8 w-8 rounded-full mx-auto" />
                <Skeleton className="h-4 w-32 mx-auto" />
                <Skeleton className="h-3 w-48 mx-auto" />
              </div>
              <div className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4 mx-auto" />
              </div>
              <div className="text-sm text-muted-foreground">
                Verifying admin access...
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Not authenticated - redirect to login
  if (!token || !user) {
    return (
      <Navigate
        to={fallbackPath}
        state={{ 
          from: location.pathname, 
          message: "Admin access required. Please log in with an admin account."
        }}
        replace
      />
    );
  }

  // Check for inactive account
  if (user.is_active === false) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Card className="w-full max-w-md mx-4">
          <CardContent className="py-8">
            <div className="text-center space-y-4">
              <UserX className="h-12 w-12 text-destructive mx-auto" />
              <div className="space-y-2">
                <h3 className="text-lg font-semibold">Account Inactive</h3>
                <p className="text-sm text-muted-foreground">
                  Your admin account has been deactivated. Please contact system administrator.
                </p>
              </div>
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground">
                  Account: {user.email}
                </p>
                <Button 
                  variant="outline" 
                  onClick={() => window.location.href = "mailto:admin@jobgenie.com"}
                  className="w-full"
                >
                  Contact Administrator
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Check admin privileges
  if (!hasAdminAccess()) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Card className="w-full max-w-md mx-4">
          <CardContent className="py-8">
            <div className="text-center space-y-4">
              <Lock className="h-12 w-12 text-destructive mx-auto" />
              <div className="space-y-2">
                <h3 className="text-lg font-semibold">Admin Access Required</h3>
                <p className="text-sm text-muted-foreground">
                  You don't have administrator privileges to access this area. 
                  Only admin users can view the admin dashboard and management tools.
                </p>
              </div>
              <div className="space-y-3">
                <div className="p-3 bg-muted rounded-lg">
                  <div className="flex items-center gap-2 text-sm">
                    <Shield className="h-4 w-4 text-muted-foreground" />
                    <span className="text-muted-foreground">Current account:</span>
                  </div>
                  <p className="text-sm font-medium mt-1">{user.email}</p>
                  <p className="text-xs text-muted-foreground">
                    Role: {user.is_admin ? "Administrator" : "User"}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button 
                    variant="outline" 
                    onClick={() => window.history.back()}
                    className="flex-1"
                  >
                    Go Back
                  </Button>
                  <Button 
                    onClick={() => window.location.href = "/"}
                    className="flex-1"
                  >
                    Go Home
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // User is authenticated and has admin privileges
  return <>{children}</>;
};

/**
 * Higher-order component for protecting admin routes
 */
export const withAdminRoute = <P extends object>(
  Component: React.ComponentType<P>
) => {
  return (props: P) => (
    <AdminRoute>
      <Component {...props} />
    </AdminRoute>
  );
};

/**
 * Hook for checking admin access in components
 */
export const useAdminAccess = () => {
  const { token, user, isLoading } = useAuthStore();
  
  const isAuthenticated = !!(token && user);
  const isAdmin = user?.is_admin === true;
  const isActive = user?.is_active !== false;
  
  return {
    isAuthenticated,
    isAdmin,
    isActive,
    isLoading,
    user,
    canAccessAdmin: isAuthenticated && isAdmin && isActive,
    hasPermission: (requiredRole: "admin" | "user" = "admin") => {
      if (!isAuthenticated || !isActive) return false;
      if (requiredRole === "admin") return isAdmin;
      return true; // For "user" role, any authenticated active user has access
    },
  };
};

export default AdminRoute; 