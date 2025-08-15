#!/bin/bash

# JobGenie Frontend Build Script
# ==============================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
MODE=${1:-production}
BUILD_TARGET=${2:-docker}

echo -e "${BLUE}🏗️ Building JobGenie Frontend${NC}"
echo "==============================="
echo -e "Mode: ${YELLOW}$MODE${NC}"
echo -e "Target: ${YELLOW}$BUILD_TARGET${NC}"

# Check if package.json exists
if [ ! -f "package.json" ]; then
    echo -e "${RED}❌ package.json not found!${NC}"
    echo "Make sure you're in the frontend directory"
    exit 1
fi

# Install dependencies
echo -e "\n${BLUE}📦 Installing dependencies...${NC}"
npm ci

# Run linting
echo -e "\n${BLUE}🔍 Running linting...${NC}"
npm run lint

# Run type checking
echo -e "\n${BLUE}🔧 Running type check...${NC}"
npm run type-check

# Run tests
echo -e "\n${BLUE}🧪 Running tests...${NC}"
npm run test:run

# Format code
echo -e "\n${BLUE}💅 Formatting code...${NC}"
npm run format

# Build based on mode
case $MODE in
    "development")
        echo -e "\n${BLUE}🔨 Building for development...${NC}"
        npm run build
        ;;
    "production")
        echo -e "\n${BLUE}🔨 Building for production...${NC}"
        NODE_ENV=production npm run build
        ;;
    *)
        echo -e "${RED}❌ Unknown mode: $MODE${NC}"
        echo "Supported modes: development, production"
        exit 1
        ;;
esac

# Verify build output
if [ -d "dist" ]; then
    echo -e "\n${GREEN}✅ Build completed successfully!${NC}"
    echo -e "\n${BLUE}📊 Build Statistics:${NC}"
    echo "Build size: $(du -sh dist 2>/dev/null || echo 'Unknown')"
    echo "Files: $(find dist -type f | wc -l)"
    
    # List main files
    echo -e "\n${BLUE}📁 Build Contents:${NC}"
    ls -la dist/
    
    if [ "$BUILD_TARGET" = "docker" ]; then
        echo -e "\n${GREEN}🐳 Ready for Docker build!${NC}"
        echo "Use: docker build -f Dockerfile.production -t jobgenie-frontend ."
    else
        echo -e "\n${GREEN}🚀 Ready for deployment!${NC}"
        echo "Serve from: ./dist/"
    fi
else
    echo -e "\n${RED}❌ Build failed - dist directory not found${NC}"
    exit 1
fi 