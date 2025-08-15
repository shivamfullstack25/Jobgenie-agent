# JobGenie Frontend Production Dockerfile
# =======================================
# Multi-stage build for React + Vite application served by Nginx

# ===================================================================
# Build Stage - Compile React application with Vite
# ===================================================================
FROM node:20-alpine AS build

# Set environment variables for build optimization
ENV NODE_ENV=production
ENV VITE_NODE_ENV=production
ENV NPM_CONFIG_LOGLEVEL=warn
ENV NPM_CONFIG_FUND=false
ENV NPM_CONFIG_AUDIT=false

# Install build dependencies for native modules
RUN apk add --no-cache python3 make g++

# Set working directory
WORKDIR /app

# Copy package files first for better Docker layer caching
COPY package.json package-lock.json* ./

# Install all dependencies (including devDependencies) for build and type-check
RUN npm ci && npm cache clean --force

# Ensure tsc is available globally (fixes Alpine/Node/npm quirks)
RUN npm install -g typescript

# Copy the rest of the source code, but do NOT overwrite node_modules
COPY . .

# Build arguments for environment configuration
ARG VITE_API_BASE_URL=http://backend:8000/api/v1
ARG VITE_WS_URL=ws://backend:8000/ws
ARG VITE_APP_NAME=JobGenie
ARG VITE_APP_VERSION=1.0.0
ARG VITE_ENVIRONMENT=production
ARG VITE_ENABLE_DARK_MODE=true
ARG VITE_ENABLE_ANALYTICS=false
ARG VITE_ENABLE_AI_FEATURES=true
ARG VITE_DEBUG=false

# Set build environment variables
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_WS_URL=$VITE_WS_URL
ENV VITE_APP_NAME=$VITE_APP_NAME
ENV VITE_APP_VERSION=$VITE_APP_VERSION
ENV VITE_ENVIRONMENT=$VITE_ENVIRONMENT
ENV VITE_ENABLE_DARK_MODE=$VITE_ENABLE_DARK_MODE
ENV VITE_ENABLE_ANALYTICS=$VITE_ENABLE_ANALYTICS
ENV VITE_ENABLE_AI_FEATURES=$VITE_ENABLE_AI_FEATURES
ENV VITE_DEBUG=$VITE_DEBUG

# Build the application (temporarily skipping TypeScript compilation)
RUN npm run build -- --mode production

# Verify build output
RUN ls -la dist/ && \
    echo "Build completed successfully" && \
    echo "Build size:" && \
    du -sh dist/

# ===================================================================
# Production Stage - Serve with Nginx
# ===================================================================
FROM nginx:1.25-alpine AS production

# Install runtime utilities
RUN apk add --no-cache curl bash tzdata

# Set timezone
ENV TZ=UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Create nginx user and directories with proper permissions
RUN addgroup -g 1001 -S nginx-app && \
    adduser -S -D -H -u 1001 -h /var/cache/nginx -s /sbin/nologin -G nginx-app -g nginx-app nginx-app

# Create required directories
RUN mkdir -p /var/cache/nginx /var/log/nginx /var/run && \
    chown -R nginx-app:nginx-app /var/cache/nginx /var/log/nginx /var/run

# Copy built application from build stage
COPY --from=build --chown=nginx-app:nginx-app /app/dist /usr/share/nginx/html

# Copy Nginx configuration
COPY --chown=nginx-app:nginx-app nginx.conf /etc/nginx/nginx.conf

# Create health check endpoint
RUN echo '<!DOCTYPE html><html><head><title>JobGenie Frontend Health</title><meta charset="utf-8"></head><body><h1>🚀 JobGenie Frontend</h1><p>Status: <strong style="color: green;">Healthy</strong></p><p>Service: Frontend (React + Nginx)</p><p>Version: 1.0.0</p><p>Timestamp: '$(date -Iseconds)'</p></body></html>' > /usr/share/nginx/html/health.html

# Create JSON health endpoint
RUN echo '{"status":"healthy","service":"jobgenie-frontend","version":"1.0.0","timestamp":"'$(date -Iseconds)'"}' > /usr/share/nginx/html/health.json

# Set proper permissions for nginx user
RUN chown -R nginx-app:nginx-app /usr/share/nginx/html

# Switch to non-root user for security
USER nginx-app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:80/health.html || exit 1

# Expose port
EXPOSE 80

# Start nginx
CMD ["nginx", "-g", "daemon off;"] 