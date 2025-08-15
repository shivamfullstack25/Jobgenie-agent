#!/bin/bash

# JobGenie Environment Variable Integration Validation Script
# ===========================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔍 JobGenie Environment Variable Integration Validation${NC}"
echo "======================================================="

# Test results
TESTS_PASSED=0
TESTS_FAILED=0
TOTAL_TESTS=0

# Function to run a test
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    echo -e "\n${BLUE}Testing: ${test_name}${NC}"
    
    if eval "$test_command"; then
        echo -e "${GREEN}✅ PASS: ${test_name}${NC}"
        ((TESTS_PASSED++))
    else
        echo -e "${RED}❌ FAIL: ${test_name}${NC}"
        ((TESTS_FAILED++))
    fi
    
    ((TOTAL_TESTS++))
}

# Function to check if file exists and has no hardcoded values
check_no_hardcoded_values() {
    local file="$1"
    local pattern="$2"
    local description="$3"
    
    if [ ! -f "$file" ]; then
        echo -e "${YELLOW}Warning: File $file not found${NC}"
        return 1
    fi
    
    if grep -q "$pattern" "$file"; then
        echo -e "${RED}Found hardcoded values in $file:${NC}"
        grep -n "$pattern" "$file" | head -5
        return 1
    fi
    
    echo -e "${GREEN}No hardcoded $description found in $file${NC}"
    return 0
}

# Function to check environment file structure
check_env_file() {
    local env_file="$1"
    local service_name="$2"
    
    if [ ! -f "$env_file" ]; then
        echo -e "${RED}Environment file $env_file not found${NC}"
        return 1
    fi
    
    echo -e "${GREEN}Environment file $env_file exists${NC}"
    
    # Check for required variables based on service
    case $service_name in
        "backend")
            required_vars=(
                "POSTGRES_USER"
                "POSTGRES_PASSWORD" 
                "POSTGRES_DB"
                "REDIS_URL"
                "SECRET_KEY"
                "OPENAI_API_KEY"
                "AGENT_BASE_URL"
                "AGENT_API_KEY"
            )
            ;;
        "agent")
            required_vars=(
                "OPENAI_API_KEY"
                "BACKEND_BASE_URL"
                "BACKEND_API_KEY"
                "REDIS_URL"
                "AGENT_API_KEY"
            )
            ;;
        "frontend")
            required_vars=(
                "VITE_API_BASE_URL"
                "VITE_WS_URL"
                "VITE_APP_NAME"
            )
            ;;
    esac
    
    missing_vars=()
    for var in "${required_vars[@]}"; do
        if ! grep -q "^${var}=" "$env_file"; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -eq 0 ]; then
        echo -e "${GREEN}All required variables present in $env_file${NC}"
        return 0
    else
        echo -e "${YELLOW}Missing variables in $env_file: ${missing_vars[*]}${NC}"
        return 1
    fi
}

echo -e "\n${BLUE}📁 Checking Environment Files${NC}"
echo "================================="

# Test environment files exist and have required variables
run_test "Backend .env.example exists and is complete" \
    "check_env_file 'backend/env.example' 'backend'"

run_test "Agent .env.example exists and is complete" \
    "check_env_file 'agent/env.example' 'agent'"

run_test "Frontend .env.example exists and is complete" \
    "check_env_file 'frontend/env.example' 'frontend'"

echo -e "\n${BLUE}🔍 Checking for Hardcoded Values${NC}"
echo "===================================="

# Test backend files for hardcoded values
run_test "Backend config has no hardcoded URLs" \
    "check_no_hardcoded_values 'backend/app/core/config.py' 'localhost\|127\.0\.0\.1\|redis://redis\|postgresql://' 'URLs'"

run_test "Backend services have no hardcoded secrets" \
    "check_no_hardcoded_values 'backend/app/services' 'sk-[a-zA-Z0-9]' 'API keys'"

# Test agent files for hardcoded values  
run_test "Agent config has no hardcoded URLs" \
    "check_no_hardcoded_values 'agent/app/core/config.py' 'localhost\|127\.0\.0\.1' 'URLs'"

run_test "Agent services have no hardcoded secrets" \
    "check_no_hardcoded_values 'agent/app/services' 'sk-[a-zA-Z0-9]' 'API keys'"

# Test frontend files for hardcoded values
run_test "Frontend config has no hardcoded URLs" \
    "check_no_hardcoded_values 'frontend/src/config/environment.ts' 'localhost\|127\.0\.0\.1' 'URLs'"

run_test "Frontend API files use environment config" \
    "! grep -r 'http://localhost' frontend/src/api/ || false"

echo -e "\n${BLUE}🐳 Checking Docker Configuration${NC}"
echo "===================================="

# Check Docker Compose configuration
run_test "Docker Compose loads .env files" \
    "grep -q 'env_file:' docker-compose.yml"

run_test "Docker Compose has no hardcoded secrets" \
    "! grep -E 'sk-[a-zA-Z0-9]|secret.*=.*['\"]' docker-compose.yml"

run_test "Frontend Dockerfile uses build args" \
    "grep -q 'ARG VITE_' frontend/Dockerfile"

echo -e "\n${BLUE}📚 Checking Configuration Loading${NC}"
echo "===================================="

# Check if services properly load environment variables
run_test "Backend loads environment with python-dotenv" \
    "grep -q 'from dotenv import load_dotenv' backend/app/core/config.py && grep -q 'load_dotenv()' backend/app/core/config.py"

run_test "Agent loads environment with python-dotenv" \
    "grep -q 'from dotenv import load_dotenv' agent/app/core/config.py && grep -q 'load_dotenv()' agent/app/core/config.py"

run_test "Frontend uses import.meta.env for variables" \
    "grep -q 'import\.meta\.env\.VITE_' frontend/src/config/environment.ts"

echo -e "\n${BLUE}🔧 Checking Validation Functions${NC}"
echo "===================================="

# Check if services have environment validation
run_test "Backend has environment validation" \
    "grep -q 'validate_environment' backend/app/core/config.py"

run_test "Agent has environment validation" \
    "grep -q 'validate_environment' agent/app/core/config.py"

run_test "Frontend validates required variables" \
    "grep -q 'validateRequiredEnvVars' frontend/src/config/environment.ts"

echo -e "\n${BLUE}📋 Validation Summary${NC}"
echo "======================"

echo -e "Total Tests: ${TOTAL_TESTS}"
echo -e "${GREEN}Passed: ${TESTS_PASSED}${NC}"
echo -e "${RED}Failed: ${TESTS_FAILED}${NC}"

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "\n${GREEN}🎉 All environment integration tests passed!${NC}"
    echo -e "${GREEN}The JobGenie project is fully environment-driven.${NC}"
    exit 0
else
    echo -e "\n${RED}❌ Some tests failed. Please review the issues above.${NC}"
    exit 1
fi 