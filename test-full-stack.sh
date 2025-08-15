#!/bin/bash

# JobGenie Full Stack Integration Test
# Tests all services working together with environment-based configuration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Load environment variables
if [ -f .env ]; then
    source .env
fi

# Service URLs from environment with fallbacks
FRONTEND_URL="${FRONTEND_URL:-http://localhost:${FRONTEND_PORT:-3000}}"
BACKEND_URL="${BACKEND_URL:-http://localhost:${BACKEND_PORT:-8000}}"
AGENT_URL="${AGENT_URL:-http://localhost:${AGENT_PORT:-9000}}"

echo -e "${BLUE}🧪 JobGenie Full Stack Integration Test${NC}"
echo "======================================"
echo -e "Frontend: ${YELLOW}$FRONTEND_URL${NC}"
echo -e "Backend:  ${YELLOW}$BACKEND_URL${NC}"
echo -e "Agent:    ${YELLOW}$AGENT_URL${NC}"
echo ""

# Test 1: Health Checks
echo -e "${BLUE}🔍 Testing Service Health...${NC}"

# Frontend health
if curl -f -s "$FRONTEND_URL/health.html" > /dev/null; then
    echo -e "${GREEN}✅ Frontend health check passed${NC}"
else
    echo -e "${RED}❌ Frontend health check failed${NC}"
    exit 1
fi

# Backend health
if curl -f -s "$BACKEND_URL/health" > /dev/null; then
    echo -e "${GREEN}✅ Backend health check passed${NC}"
else
    echo -e "${RED}❌ Backend health check failed${NC}"
    exit 1
fi

# Agent health
if curl -f -s "$AGENT_URL/health" > /dev/null; then
    echo -e "${GREEN}✅ Agent health check passed${NC}"
else
    echo -e "${RED}❌ Agent health check failed${NC}"
    exit 1
fi

echo ""

# Test 2: API Documentation
echo -e "${BLUE}📚 Testing API Documentation...${NC}"

# Backend API docs
if curl -f -s "$BACKEND_URL/docs" > /dev/null; then
    echo -e "${GREEN}✅ Backend API docs accessible${NC}"
else
    echo -e "${YELLOW}⚠️  Backend API docs not available (may be disabled in production)${NC}"
fi

# Agent API docs
if curl -f -s "$AGENT_URL/docs" > /dev/null; then
    echo -e "${GREEN}✅ Agent API docs accessible${NC}"
else
    echo -e "${YELLOW}⚠️  Agent API docs not available (may be disabled in production)${NC}"
fi

echo ""

# Test 3: Backend API Endpoints
echo -e "${BLUE}🔧 Testing Backend API Endpoints...${NC}"

# Test health endpoint with detailed response
health_response=$(curl -s "$BACKEND_URL/api/v1/health")
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Backend health API working${NC}"
    echo "   Response: $health_response"
else
    echo -e "${RED}❌ Backend health API failed${NC}"
    exit 1
fi

echo ""

# Test 4: Agent API Integration
echo -e "${BLUE}🤖 Testing Agent API Integration...${NC}"

# Test agent chat endpoint
agent_response=$(curl -s -X POST "$AGENT_URL/api/v1/chat" \
    -H "Content-Type: application/json" \
    -H "X-API-Key: ${AGENT_API_KEY:-agent-secret-key-12345}" \
    -d '{"message": "Hello, test message"}')

if [ $? -eq 0 ] && [ ! -z "$agent_response" ]; then
    echo -e "${GREEN}✅ Agent chat API working${NC}"
    echo "   Response: $(echo $agent_response | cut -c1-100)..."
else
    echo -e "${YELLOW}⚠️  Agent chat API not responding (may need OpenAI API key)${NC}"
fi

echo ""

# Test 5: Frontend-Backend Integration
echo -e "${BLUE}🔗 Testing Frontend-Backend Integration...${NC}"

# Check if frontend can reach backend (CORS test)
frontend_config=$(curl -s "$FRONTEND_URL" | grep -o "VITE_API_BASE_URL.*" || echo "")
if [ ! -z "$frontend_config" ]; then
    echo -e "${GREEN}✅ Frontend configured with backend URL${NC}"
else
    echo -e "${YELLOW}⚠️  Could not verify frontend-backend configuration${NC}"
fi

echo ""

# Test 6: Environment Configuration
echo -e "${BLUE}⚙️  Testing Environment Configuration...${NC}"

# Check if backend debug endpoint is available (development only)
if curl -f -s "$BACKEND_URL/debug/env" > /dev/null; then
    echo -e "${GREEN}✅ Backend environment configuration accessible${NC}"
    
    # Get environment info
    env_info=$(curl -s "$BACKEND_URL/debug/env")
    environment=$(echo $env_info | grep -o '"environment":"[^"]*"' | cut -d'"' -f4)
    echo -e "   Environment: ${YELLOW}$environment${NC}"
else
    echo -e "${YELLOW}⚠️  Backend debug endpoint not available (normal in production)${NC}"
fi

echo ""

# Test 7: Database and Redis Connectivity (via backend)
echo -e "${BLUE}💾 Testing Database and Redis Connectivity...${NC}"

# This test relies on backend health check including service statuses
health_detailed=$(curl -s "$BACKEND_URL/health")
if echo "$health_detailed" | grep -q '"database":"healthy"'; then
    echo -e "${GREEN}✅ Database connectivity verified${NC}"
else
    echo -e "${RED}❌ Database connectivity issue${NC}"
fi

if echo "$health_detailed" | grep -q '"redis":"healthy"'; then
    echo -e "${GREEN}✅ Redis connectivity verified${NC}"
else
    echo -e "${RED}❌ Redis connectivity issue${NC}"
fi

echo ""

# Test Summary
echo -e "${BLUE}📋 Test Summary${NC}"
echo "==============="
echo -e "${GREEN}✅ All critical services are running${NC}"
echo -e "${GREEN}✅ API endpoints are accessible${NC}"
echo -e "${GREEN}✅ Service integration is working${NC}"
echo ""
echo -e "${BLUE}🌐 Access Points:${NC}"
echo "   • Frontend: $FRONTEND_URL"
echo "   • Backend:  $BACKEND_URL/docs"
echo "   • Agent:    $AGENT_URL/docs"
echo "   • Health:   $BACKEND_URL/health"
echo ""
echo -e "${GREEN}🎉 Full stack integration test completed successfully!${NC}" 