#!/bin/bash
set -e

# JobGenie Frontend Docker Entrypoint Script
# Handles environment configuration and Nginx startup

echo "🚀 Starting JobGenie Frontend..."

# Function to substitute environment variables in files
substitute_env_vars() {
    echo "🔧 Substituting environment variables..."
    
    # List of environment variables to substitute
    ENV_VARS=(
        "VITE_API_URL"
        "VITE_APP_TITLE"
        "VITE_APP_VERSION"
        "VITE_ENVIRONMENT"
        "VITE_WEBSOCKET_URL"
        "VITE_ANALYTICS_ID"
    )
    
    # Find all JavaScript files in the build output
    find /usr/share/nginx/html -name "*.js" -type f | while read -r file; do
        echo "Processing: $file"
        
        # Substitute each environment variable
        for var in "${ENV_VARS[@]}"; do
            if [ -n "${!var}" ]; then
                # Replace placeholder with actual value
                sed -i "s|__${var}__|${!var}|g" "$file" 2>/dev/null || true
                echo "  ✅ Substituted $var"
            fi
        done
    done
    
    # Also substitute in index.html
    if [ -f "/usr/share/nginx/html/index.html" ]; then
        for var in "${ENV_VARS[@]}"; do
            if [ -n "${!var}" ]; then
                sed -i "s|__${var}__|${!var}|g" "/usr/share/nginx/html/index.html" 2>/dev/null || true
            fi
        done
        echo "  ✅ Substituted variables in index.html"
    fi
}

# Function to validate frontend files
validate_frontend() {
    echo "🔍 Validating frontend files..."
    
    # Check if index.html exists
    if [ ! -f "/usr/share/nginx/html/index.html" ]; then
        echo "❌ Error: index.html not found!"
        exit 1
    fi
    
    # Check if static assets exist
    if [ ! -d "/usr/share/nginx/html/assets" ]; then
        echo "⚠️  Warning: assets directory not found"
    fi
    
    # Count files
    file_count=$(find /usr/share/nginx/html -type f | wc -l)
    echo "📁 Found $file_count files in build output"
    
    echo "✅ Frontend validation completed"
}

# Function to configure Nginx
configure_nginx() {
    echo "🔧 Configuring Nginx..."
    
    # Set backend URL if provided
    if [ -n "$BACKEND_URL" ]; then
        echo "🔗 Setting backend URL to: $BACKEND_URL"
        sed -i "s|http://backend:8000|$BACKEND_URL|g" /etc/nginx/conf.d/default.conf
    fi
    
    # Configure worker processes based on CPU cores
    cpu_cores=$(nproc)
    echo "🖥️  Detected $cpu_cores CPU cores"
    sed -i "s|worker_processes auto|worker_processes $cpu_cores|g" /etc/nginx/nginx.conf
    
    # Test Nginx configuration
    if nginx -t; then
        echo "✅ Nginx configuration is valid"
    else
        echo "❌ Nginx configuration is invalid!"
        exit 1
    fi
}

# Function to show configuration
show_configuration() {
    echo "📋 JobGenie Frontend Configuration:"
    echo "  API URL: ${VITE_API_URL:-'Not set'}"
    echo "  App Title: ${VITE_APP_TITLE:-'JobGenie'}"
    echo "  Version: ${VITE_APP_VERSION:-'1.0.0'}"
    echo "  Environment: ${VITE_ENVIRONMENT:-'production'}"
    echo "  Backend URL: ${BACKEND_URL:-'http://backend:8000'}"
    echo "  WebSocket URL: ${VITE_WEBSOCKET_URL:-'ws://localhost:8000'}"
}

# Function to setup error pages
setup_error_pages() {
    echo "📄 Setting up error pages..."
    
    # Create custom 404 page if it doesn't exist
    if [ ! -f "/usr/share/nginx/html/404.html" ]; then
        cat > /usr/share/nginx/html/404.html << 'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>404 - Page Not Found | JobGenie</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
        h1 { color: #e74c3c; }
        a { color: #3498db; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>404 - Page Not Found</h1>
    <p>The page you're looking for doesn't exist.</p>
    <a href="/">Return to JobGenie</a>
</body>
</html>
EOF
        echo "  ✅ Created 404.html"
    fi
    
    # Create custom 50x page if it doesn't exist
    if [ ! -f "/usr/share/nginx/html/50x.html" ]; then
        cat > /usr/share/nginx/html/50x.html << 'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Server Error | JobGenie</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
        h1 { color: #e74c3c; }
        a { color: #3498db; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>Server Error</h1>
    <p>Something went wrong. Please try again later.</p>
    <a href="/">Return to JobGenie</a>
</body>
</html>
EOF
        echo "  ✅ Created 50x.html"
    fi
}

# Function to wait for backend (optional)
wait_for_backend() {
    if [ "$WAIT_FOR_BACKEND" = "true" ]; then
        echo "⏳ Waiting for backend to be ready..."
        
        backend_host=${BACKEND_URL:-"http://backend:8000"}
        backend_host=$(echo $backend_host | sed 's|http://||' | sed 's|https://||' | cut -d':' -f1)
        backend_port=$(echo ${BACKEND_URL:-"http://backend:8000"} | sed 's|http://||' | sed 's|https://||' | cut -d':' -f2 | cut -d'/' -f1)
        
        if [ "$backend_port" = "$backend_host" ]; then
            backend_port="8000"
        fi
        
        max_attempts=30
        attempt=1
        
        while [ $attempt -le $max_attempts ]; do
            if timeout 3 bash -c "</dev/tcp/$backend_host/$backend_port" 2>/dev/null; then
                echo "✅ Backend is ready!"
                break
            fi
            
            echo "⏳ Attempt $attempt/$max_attempts - Backend not ready, waiting..."
            sleep 2
            attempt=$((attempt + 1))
        done
        
        if [ $attempt -gt $max_attempts ]; then
            echo "⚠️  Warning: Backend not reachable after $max_attempts attempts"
            echo "   Continuing with frontend startup..."
        fi
    fi
}

# Main execution
main() {
    echo "🎯 JobGenie Frontend Initialization"
    echo "====================================="
    
    # Show configuration
    show_configuration
    
    # Validate frontend files
    validate_frontend
    
    # Substitute environment variables
    substitute_env_vars
    
    # Configure Nginx
    configure_nginx
    
    # Setup error pages
    setup_error_pages
    
    # Wait for backend if requested
    wait_for_backend
    
    echo "🎉 Frontend initialization completed successfully!"
    echo "🌐 Starting Nginx web server..."
    echo "====================================="
    
    # Execute the command passed to the script
    exec "$@"
}

# Handle script arguments
case "$1" in
    "bash"|"sh"|"/bin/bash"|"/bin/sh")
        # If running shell, skip initialization
        exec "$@"
        ;;
    "nginx")
        # Default: run full initialization
        main "$@"
        ;;
    *)
        # For any other command, run initialization first
        main "$@"
        ;;
esac 