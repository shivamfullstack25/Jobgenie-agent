#!/bin/bash

# JobGenie Deployment Test Script
# ==============================

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "🧪 Testing JobGenie Deployment"
echo "=============================="

# Test 1: Check if services are running
echo -e "\n1️⃣ Checking if services are running..."

services=("jobgenie-postgres" "jobgenie-redis" "jobgenie-agent" "jobgenie-backend" "jobgenie-frontend")
for service in "${services[@]}"; do
    if docker ps --format "table {{.Names}}" | grep -q "$service"; then
        echo -e "${GREEN}✅ $service is running${NC}"
    else
        echo -e "${RED}❌ $service is not running${NC}"
    fi
done

# Test 2: Health check endpoints
echo -e "\n2️⃣ Testing health endpoints..."

# Frontend
if curl -f -s http://localhost:3000 > /dev/null; then
    echo -e "${GREEN}✅ Frontend (3000) is accessible${NC}"
else
    echo -e "${RED}❌ Frontend (3000) is not accessible${NC}"
fi

# Backend health
if curl -f -s http://localhost:8000/health > /dev/null; then
    echo -e "${GREEN}✅ Backend (8000) health check passed${NC}"
else
    echo -e "${RED}❌ Backend (8000) health check failed${NC}"
fi

# Agent health
if curl -f -s http://localhost:9000/health > /dev/null; then
    echo -e "${GREEN}✅ Agent (9000) health check passed${NC}"
else
    echo -e "${RED}❌ Agent (9000) health check failed${NC}"
fi

# Test 3: Database connectivity
echo -e "\n3️⃣ Testing database connectivity..."

if docker exec jobgenie-postgres pg_isready -U jobgenie_user > /dev/null 2>&1; then
    echo -e "${GREEN}✅ PostgreSQL is ready${NC}"
else
    echo -e "${RED}❌ PostgreSQL is not ready${NC}"
fi

# Test 4: Redis connectivity
echo -e "\n4️⃣ Testing Redis connectivity..."

if docker exec jobgenie-redis redis-cli ping | grep -q "PONG"; then
    echo -e "${GREEN}✅ Redis is responding${NC}"
else
    echo -e "${RED}❌ Redis is not responding${NC}"
fi

# Test 5: Service communication
echo -e "\n5️⃣ Testing service communication..."

# Backend → Agent communication
echo "Testing backend → agent communication..."
response=$(docker exec jobgenie-backend curl -s http://agent:9000/health 2>/dev/null || echo "failed")
if [[ "$response" == *"healthy"* ]]; then
    echo -e "${GREEN}✅ Backend can reach Agent service${NC}"
else
    echo -e "${RED}❌ Backend cannot reach Agent service${NC}"
fi

# Test 6: API endpoints
echo -e "\n6️⃣ Testing API endpoints..."

# Backend API
echo "Testing backend API..."
if curl -f -s "http://localhost:8000/api/v1/health" > /dev/null; then
    echo -e "${GREEN}✅ Backend API is responding${NC}"
else
    echo -e "${RED}❌ Backend API is not responding${NC}"
fi

# Agent API
echo "Testing agent API..."
agent_response=$(curl -s -X POST "http://localhost:9000/api/v1/chat" \
    -H "Content-Type: application/json" \
    -d '{"message": "Hello"}' 2>/dev/null || echo "failed")

if [[ "$agent_response" != "failed" && "$agent_response" == *"response"* ]]; then
    echo -e "${GREEN}✅ Agent API is responding${NC}"
else
    echo -e "${YELLOW}⚠️  Agent API may require authentication or is not fully ready${NC}"
fi

# Test 7: Check logs for errors
echo -e "\n7️⃣ Checking recent logs for errors..."

echo "Checking backend logs..."
backend_errors=$(docker logs jobgenie-backend --tail=20 2>&1 | grep -i error | wc -l)
if [ "$backend_errors" -eq 0 ]; then
    echo -e "${GREEN}✅ No recent errors in backend logs${NC}"
else
    echo -e "${YELLOW}⚠️  Found $backend_errors error(s) in backend logs${NC}"
fi

echo "Checking agent logs..."
agent_errors=$(docker logs jobgenie-agent --tail=20 2>&1 | grep -i error | wc -l)
if [ "$agent_errors" -eq 0 ]; then
    echo -e "${GREEN}✅ No recent errors in agent logs${NC}"
else
    echo -e "${YELLOW}⚠️  Found $agent_errors error(s) in agent logs${NC}"
fi

# Summary
echo -e "\n📊 Test Summary"
echo "==============="
echo -e "${GREEN}✅ Services that should be accessible:${NC}"
echo "   • Frontend: http://localhost:3000"
echo "   • Backend:  http://localhost:8000/docs"
echo "   • Agent:    http://localhost:9000/docs"
echo ""
echo -e "${YELLOW}🔧 To debug issues:${NC}"
echo "   • View logs: docker-compose -f docker-compose.new.yml logs -f [service]"
echo "   • Check status: docker-compose -f docker-compose.new.yml ps"
echo "   • Restart service: docker-compose -f docker-compose.new.yml restart [service]"
echo ""
echo -e "${GREEN}🎉 Deployment test completed!${NC}" 