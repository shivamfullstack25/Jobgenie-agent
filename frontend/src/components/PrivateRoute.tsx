/**
 * Private Route Component for JobGenie.
 * 
 * Provides authentication protection for routes with loading states,
 * role-based access control, and proper redirects for unauthorized access.
 */

import React, { useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "@/store/authStore";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertCircle, Lock, LogIn, UserX } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";

interface PrivateRouteProps {
  children: React.ReactNode;
  requiredRole?: "user" | "admin";
  fallbackPath?: string;
}

export const PrivateRoute: React.FC<PrivateRouteProps> = ({
  children,
  requiredRole = "user",
  fallbackPath = "/login",
}) => {
  const { token, user, isLoading, checkAuthStatus } = useAuthStore();
  const location = useLocation();
  const [isInitializing, setIsInitializing] = useState(true);

  /**
   * Initialize authentication status check
   */
  useEffect(() => {
    const initializeAuth = async () => {
      try {
        // Check if we have a token and need to validate it
        if (token && !user) {
          await checkAuthStatus();
        }
      } catch (error) {
        console.error("Authentication check failed:", error);
      } finally {
        setIsInitializing(false);
      }
    };

    initializeAuth();
  }, [token, user, checkAuthStatus]);

  /**
   * Check if user has required role
   */
  const hasRequiredRole = (): boolean => {
    if (!user) return false;
    
    // If no specific role required, any authenticated user is allowed
    if (requiredRole === "user") {
      return true;
    }
    
    // Admin role check
    if (requiredRole === "admin") {
      return user.is_admin === true;
    }
    
    return false;
  };

  // Show loading state while initializing or checking auth
  if (isInitializing || isLoading) {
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
        state={{ from: location.pathname }}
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
                  Your account has been deactivated. Please contact support for assistance.
                </p>
              </div>
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground">
                  Account: {user.email}
                </p>
                <Button 
                  variant="outline" 
                  onClick={() => window.location.href = "mailto:support@jobgenie.com"}
                  className="w-full"
                >
                  Contact Support
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Check role-based access
  if (!hasRequiredRole()) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Card className="w-full max-w-md mx-4">
          <CardContent className="py-8">
            <div className="text-center space-y-4">
              <Lock className="h-12 w-12 text-destructive mx-auto" />
              <div className="space-y-2">
                <h3 className="text-lg font-semibold">Access Denied</h3>
                <p className="text-sm text-muted-foreground">
                  You don't have permission to access this page. 
                  {requiredRole === "admin" && " Admin privileges required."}
                </p>
              </div>
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground">
                  Signed in as: {user.email}
                  {user.is_admin && " (Admin)"}
                </p>
                <Button 
                  variant="outline" 
                  onClick={() => window.history.back()}
                  className="w-full"
                >
                  Go Back
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // User is authenticated and has required permissions
  return <>{children}</>;
};

/**
 * Higher-order component for protecting routes
 */
export const withPrivateRoute = <P extends object>(
  Component: React.ComponentType<P>,
  requiredRole?: "user" | "admin"
) => {
  return (props: P) => (
    <PrivateRoute requiredRole={requiredRole}>
      <Component {...props} />
    </PrivateRoute>
  );
};

/**
 * Hook for checking authentication status in components
 */
export const useAuthGuard = (requiredRole?: "user" | "admin") => {
  const { token, user, isLoading } = useAuthStore();
  
  const isAuthenticated = !!(token && user);
  const hasRole = requiredRole ? 
    (user?.is_admin && requiredRole === "admin") || requiredRole === "user" :
    true;
  
  return {
    isAuthenticated,
    hasRole: isAuthenticated && hasRole,
    isLoading,
    user,
    canAccess: isAuthenticated && hasRole && user?.is_active !== false,
  };
};

export default PrivateRoute; 