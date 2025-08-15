#!/bin/bash

# JobGenie Platform Startup Script
# Comprehensive startup with environment validation and service monitoring

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🚀 Starting JobGenie Platform${NC}"
echo "==============================="

# Load environment variables
if [ -f .env ]; then
    echo -e "${BLUE}📁 Loading environment variables...${NC}"
    source .env
else
    echo -e "${YELLOW}⚠️  No .env file found, using defaults${NC}"
fi

# Set URLs from environment with fallbacks
FRONTEND_URL="http://localhost:${FRONTEND_PORT:-3000}"
BACKEND_URL="http://localhost:${BACKEND_PORT:-8000}"
AGENT_URL="http://localhost:${AGENT_PORT:-9000}"

# Environment validation
echo -e "\n${BLUE}🔍 Validating Environment...${NC}"

# Check critical environment variables
required_vars=("POSTGRES_USER" "POSTGRES_PASSWORD" "POSTGRES_DB" "REDIS_URL" "SECRET_KEY")
missing_vars=()

for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        missing_vars+=("$var")
    fi
done

if [ ${#missing_vars[@]} -ne 0 ]; then
    echo -e "${RED}❌ Missing required environment variables:${NC}"
    printf '%s\n' "${missing_vars[@]}"
    echo -e "${YELLOW}💡 Run './setup-env.sh' to configure environment${NC}"
    exit 1
fi

# Check if OpenAI API key is set
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
    echo -e "${YELLOW}⚠️  OPENAI_API_KEY not configured - AI features will be limited${NC}"
fi

echo -e "${GREEN}✅ Environment validation passed${NC}"

# Start services with Docker Compose
echo -e "\n${BLUE}🐳 Starting Docker Services...${NC}"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Stop any existing containers
echo -e "${BLUE}🛑 Stopping existing containers...${NC}"
docker-compose down --remove-orphans

# Start services in background
echo -e "${BLUE}⚡ Starting all services...${NC}"
docker-compose up -d --build

# Wait for services to be ready
echo -e "\n${BLUE}⏳ Waiting for services to start...${NC}"

# Function to wait for service
wait_for_service() {
    local url=$1
    local name=$2
    local timeout=${3:-60}
    local count=0
    
    echo -e "${BLUE}   Waiting for $name...${NC}"
    
    while [ $count -lt $timeout ]; do
        if curl -f -s "$url" >/dev/null 2>&1; then
            echo -e "${GREEN}   ✅ $name is ready${NC}"
            return 0
        fi
        
        sleep 2
        count=$((count + 2))
        
        # Show progress every 10 seconds
        if [ $((count % 10)) -eq 0 ]; then
            echo -e "${YELLOW}   ⏱️  Still waiting for $name (${count}s)...${NC}"
        fi
    done
    
    echo -e "${RED}   ❌ $name failed to start within ${timeout}s${NC}"
    return 1
}

# Wait for Agent service first (as backend depends on it)
wait_for_service "$AGENT_URL/health" "Agent Service" 120

# Wait for Backend API
wait_for_service "$BACKEND_URL/health" "Backend API" 90

# Wait for Frontend
wait_for_service "$FRONTEND_URL/health.html" "Frontend" 60

# Verify service integration
echo -e "\n${BLUE}🔗 Verifying Service Integration...${NC}"

# Test backend-agent communication
agent_health=$(curl -s "$BACKEND_URL/health" | grep -o '"agent":"[^"]*"' | cut -d'"' -f4 2>/dev/null || echo "unknown")
if [ "$agent_health" = "healthy" ]; then
    echo -e "${GREEN}✅ Backend-Agent communication verified${NC}"
else
    echo -e "${YELLOW}⚠️  Backend-Agent communication issue detected${NC}"
fi

# Check database connectivity
db_health=$(curl -s "$BACKEND_URL/health" | grep -o '"database":"[^"]*"' | cut -d'"' -f4 2>/dev/null || echo "unknown")
if [ "$db_health" = "healthy" ]; then
    echo -e "${GREEN}✅ Database connectivity verified${NC}"
else
    echo -e "${RED}❌ Database connectivity issue${NC}"
fi

# Check Redis connectivity
redis_health=$(curl -s "$BACKEND_URL/health" | grep -o '"redis":"[^"]*"' | cut -d'"' -f4 2>/dev/null || echo "unknown")
if [ "$redis_health" = "healthy" ]; then
    echo -e "${GREEN}✅ Redis connectivity verified${NC}"
else
    echo -e "${RED}❌ Redis connectivity issue${NC}"
fi

# Display startup summary
echo -e "\n${GREEN}🎉 JobGenie Platform Started Successfully!${NC}"
echo "========================================"
echo ""
echo -e "${BLUE}📱 Access Points:${NC}"
echo "  Frontend:     $FRONTEND_URL"
echo "  Backend API:  $BACKEND_URL"
echo "  Agent API:    $AGENT_URL"
echo "  API Docs:     $BACKEND_URL/docs"
echo ""
echo -e "${BLUE}🔧 Management:${NC}"
echo "  Logs:         docker-compose logs -f"
echo "  Stop:         docker-compose down"
echo "  Restart:      docker-compose restart"
echo "  Status:       docker-compose ps"
echo ""
echo -e "${BLUE}⚙️  Environment:${NC}"
echo "  Mode:         ${ENVIRONMENT:-development}"
echo "  Debug:        ${DEBUG:-false}"
echo "  AI Features:  $([ -n "$OPENAI_API_KEY" ] && [ "$OPENAI_API_KEY" != "your-openai-api-key-here" ] && echo "Enabled" || echo "Limited")"
echo ""

# Show service status
echo -e "${BLUE}📊 Service Status:${NC}"
docker-compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo -e "${GREEN}✨ JobGenie is ready for use!${NC}"
echo -e "${BLUE}💡 Visit $FRONTEND_URL to get started${NC}" 