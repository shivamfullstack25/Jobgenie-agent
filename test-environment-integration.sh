#!/bin/bash

# JobGenie Environment Integration Test Suite
# ===========================================
# Comprehensive testing of environment variable loading across all services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Test configuration
TEMP_DIR="test_env_temp"
BACKUP_DIR="test_env_backup"
TEST_RESULTS=()

echo -e "${BLUE}🧪 JobGenie Environment Integration Test Suite${NC}"
echo "=============================================="

# Setup test environment
setup_test_environment() {
    echo -e "\n${BLUE}🔧 Setting up test environment${NC}"
    
    # Create backup of existing files
    mkdir -p "$BACKUP_DIR"
    
    for service in frontend backend agent; do
        if [[ -f "$service/.env" ]]; then
            cp "$service/.env" "$BACKUP_DIR/$service.env.backup"
        fi
    done
    
    if [[ -f ".env" ]]; then
        cp ".env" "$BACKUP_DIR/main.env.backup"
    fi
    
    # Create test directory
    mkdir -p "$TEMP_DIR"
    
    echo -e "${GREEN}✅ Test environment setup complete${NC}"
}

# Cleanup test environment
cleanup_test_environment() {
    echo -e "\n${BLUE}🧹 Cleaning up test environment${NC}"
    
    # Restore backup files
    for service in frontend backend agent; do
        if [[ -f "$BACKUP_DIR/$service.env.backup" ]]; then
            cp "$BACKUP_DIR/$service.env.backup" "$service/.env"
        fi
    done
    
    if [[ -f "$BACKUP_DIR/main.env.backup" ]]; then
        cp "$BACKUP_DIR/main.env.backup" ".env"
    fi
    
    # Remove test directories
    rm -rf "$TEMP_DIR" "$BACKUP_DIR"
    
    echo -e "${GREEN}✅ Cleanup complete${NC}"
}

# Add test result
add_test_result() {
    local test_name="$1"
    local status="$2"
    local message="$3"
    
    TEST_RESULTS+=("$status|$test_name|$message")
    
    if [[ "$status" == "PASS" ]]; then
        echo -e "  ${GREEN}✅ $test_name${NC}"
    else
        echo -e "  ${RED}❌ $test_name: $message${NC}"
    fi
}

# Test 1: Environment File Creation
test_env_file_creation() {
    echo -e "\n${BLUE}🔍 Test 1: Environment File Creation${NC}"
    
    # Test frontend environment creation
    if [[ -f "frontend/env.example" ]]; then
        cp "frontend/env.example" "frontend/.env"
        add_test_result "Frontend .env creation" "PASS" "Created from template"
    else
        add_test_result "Frontend .env creation" "FAIL" "Template not found"
    fi
    
    # Test backend environment creation
    if [[ -f "backend/env.example" ]]; then
        cp "backend/env.example" "backend/.env"
        add_test_result "Backend .env creation" "PASS" "Created from template"
    else
        add_test_result "Backend .env creation" "FAIL" "Template not found"
    fi
    
    # Test agent environment creation
    if [[ -f "agent/env.example" ]]; then
        cp "agent/env.example" "agent/.env"
        add_test_result "Agent .env creation" "PASS" "Created from template"
    else
        add_test_result "Agent .env creation" "FAIL" "Template not found"
    fi
    
    # Test main environment creation
    if [[ -f "env.template" ]]; then
        cp "env.template" ".env"
        add_test_result "Main .env creation" "PASS" "Created from template"
    else
        add_test_result "Main .env creation" "FAIL" "Template not found"
    fi
}

# Test 2: Environment Variable Parsing
test_env_variable_parsing() {
    echo -e "\n${BLUE}🔍 Test 2: Environment Variable Parsing${NC}"
    
    # Create test environment files with known values
    
    # Frontend test
    cat > "frontend/.env" << 'EOF'
VITE_API_BASE_URL=http://test-backend:8000/api/v1
VITE_APP_NAME=TestJobGenie
VITE_ENVIRONMENT=test
VITE_ENABLE_DARK_MODE=true
VITE_DEBUG=false
EOF
    
    # Backend test  
    cat > "backend/.env" << 'EOF'
POSTGRES_USER=test_user
POSTGRES_PASSWORD=test_password
POSTGRES_DB=test_db
DATABASE_HOST=test_postgres
REDIS_URL=redis://test_redis:6379/0
OPENAI_API_KEY=sk-test-key-12345
SECRET_KEY=test-secret-key-for-testing-purposes
AGENT_BASE_URL=http://test_agent:9000
EOF
    
    # Agent test
    cat > "agent/.env" << 'EOF'
OPENAI_API_KEY=sk-test-key-12345
PLAYWRIGHT_HEADLESS=true
LANGCHAIN_VERBOSE=false
REDIS_URL=redis://test_redis:6379/0
API_KEY=test-agent-key-12345
EOF
    
    add_test_result "Environment variable parsing setup" "PASS" "Test files created"
}

# Test 3: Python dotenv Loading (Backend)
test_backend_env_loading() {
    echo -e "\n${BLUE}🔍 Test 3: Backend Environment Loading${NC}"
    
    # Create test Python script to validate backend config loading
    cat > "$TEMP_DIR/test_backend_config.py" << 'EOF'
import sys
import os
sys.path.append('backend')

try:
    from app.core.config import settings
    
    # Test database configuration
    assert settings.postgres_user == "test_user", f"Expected test_user, got {settings.postgres_user}"
    assert settings.postgres_password == "test_password", f"Expected test_password, got {settings.postgres_password}"
    assert settings.postgres_db == "test_db", f"Expected test_db, got {settings.postgres_db}"
    
    # Test Redis configuration
    assert "test_redis" in settings.redis_url, f"Expected test_redis in redis_url, got {settings.redis_url}"
    
    # Test OpenAI configuration
    assert settings.openai_api_key == "sk-test-key-12345", f"Expected test key, got {settings.openai_api_key}"
    
    # Test Agent configuration
    assert settings.agent_base_url == "http://test_agent:9000", f"Expected test agent URL, got {settings.agent_base_url}"
    
    print("✅ Backend environment loading: PASS")
    
except Exception as e:
    print(f"❌ Backend environment loading: FAIL - {e}")
    sys.exit(1)
EOF
    
    # Run backend config test
    if cd backend && python "../$TEMP_DIR/test_backend_config.py" 2>/dev/null; then
        add_test_result "Backend environment loading" "PASS" "All variables loaded correctly"
    else
        add_test_result "Backend environment loading" "FAIL" "Configuration loading failed"
    fi
    
    cd ..
}

# Test 4: Python dotenv Loading (Agent)
test_agent_env_loading() {
    echo -e "\n${BLUE}🔍 Test 4: Agent Environment Loading${NC}"
    
    # Create test Python script to validate agent config loading
    cat > "$TEMP_DIR/test_agent_config.py" << 'EOF'
import sys
import os
sys.path.append('agent')

try:
    from app.core.config import settings
    
    # Test OpenAI configuration
    assert settings.openai_api_key == "sk-test-key-12345", f"Expected test key, got {settings.openai_api_key}"
    
    # Test Playwright configuration
    assert settings.playwright_headless == True, f"Expected True, got {settings.playwright_headless}"
    
    # Test LangChain configuration
    assert settings.langchain_verbose == False, f"Expected False, got {settings.langchain_verbose}"
    
    # Test Redis configuration
    assert "test_redis" in settings.redis_url, f"Expected test_redis in redis_url, got {settings.redis_url}"
    
    # Test API configuration
    assert settings.api_key == "test-agent-key-12345", f"Expected test API key, got {settings.api_key}"
    
    print("✅ Agent environment loading: PASS")
    
except Exception as e:
    print(f"❌ Agent environment loading: FAIL - {e}")
    sys.exit(1)
EOF
    
    # Run agent config test
    if cd agent && python "../$TEMP_DIR/test_agent_config.py" 2>/dev/null; then
        add_test_result "Agent environment loading" "PASS" "All variables loaded correctly"
    else
        add_test_result "Agent environment loading" "FAIL" "Configuration loading failed"
    fi
    
    cd ..
}

# Test 5: Docker Compose Environment Integration
test_docker_compose_env() {
    echo -e "\n${BLUE}🔍 Test 5: Docker Compose Environment Integration${NC}"
    
    # Check if docker-compose.yml includes env_file directives
    if grep -q "env_file:" docker-compose.yml; then
        add_test_result "Docker Compose env_file directive" "PASS" "Found env_file configurations"
    else
        add_test_result "Docker Compose env_file directive" "FAIL" "Missing env_file configurations"
    fi
    
    # Check for service-specific environment sections
    services=("frontend" "backend" "agent")
    for service in "${services[@]}"; do
        if grep -A 10 "^  $service:" docker-compose.yml | grep -q "env_file:"; then
            add_test_result "Docker Compose $service env_file" "PASS" "Service has env_file configuration"
        else
            add_test_result "Docker Compose $service env_file" "FAIL" "Service missing env_file configuration"
        fi
    done
}

# Test 6: Environment Variable Substitution
test_env_variable_substitution() {
    echo -e "\n${BLUE}🔍 Test 6: Environment Variable Substitution${NC}"
    
    # Create test .env file with substitution variables
    cat > ".env" << 'EOF'
POSTGRES_USER=test_user
POSTGRES_PASSWORD=test_password
POSTGRES_DB=test_db
REDIS_PASSWORD=test_redis_password
ENVIRONMENT=test
DEBUG=true
EOF
    
    # Test if docker-compose can substitute variables
    if docker-compose config 2>/dev/null | grep -q "test_user"; then
        add_test_result "Docker Compose variable substitution" "PASS" "Variables substituted correctly"
    else
        add_test_result "Docker Compose variable substitution" "FAIL" "Variable substitution failed"
    fi
}

# Test 7: Frontend Environment Build Args
test_frontend_build_args() {
    echo -e "\n${BLUE}🔍 Test 7: Frontend Build Args Integration${NC}"
    
    # Check if docker-compose.yml includes build args for frontend
    if grep -A 20 "frontend:" docker-compose.yml | grep -q "args:"; then
        add_test_result "Frontend build args" "PASS" "Build args configured"
    else
        add_test_result "Frontend build args" "FAIL" "Build args not configured"
    fi
    
    # Check for Vite environment variables in build args
    if grep -A 30 "frontend:" docker-compose.yml | grep -q "VITE_"; then
        add_test_result "Frontend Vite build args" "PASS" "Vite variables in build args"
    else
        add_test_result "Frontend Vite build args" "FAIL" "Vite variables missing from build args"
    fi
}

# Test 8: Configuration Validation
test_configuration_validation() {
    echo -e "\n${BLUE}🔍 Test 8: Configuration Validation${NC}"
    
    # Test environment manager validation
    if [[ -f "environment-manager.sh" ]]; then
        if ./environment-manager.sh validate 2>/dev/null; then
            add_test_result "Environment manager validation" "PASS" "Validation script works"
        else
            add_test_result "Environment manager validation" "FAIL" "Validation found issues"
        fi
    else
        add_test_result "Environment manager validation" "FAIL" "Environment manager script not found"
    fi
}

# Test 9: Service Health with Environment Variables
test_service_health() {
    echo -e "\n${BLUE}🔍 Test 9: Service Health with Environment Variables${NC}"
    
    # Test if services can start with environment configuration
    # Note: This is a dry-run test, not actually starting services
    
    if docker-compose config >/dev/null 2>&1; then
        add_test_result "Docker Compose configuration validation" "PASS" "Configuration is valid"
    else
        add_test_result "Docker Compose configuration validation" "FAIL" "Configuration has errors"
    fi
}

# Test 10: Environment Switching
test_environment_switching() {
    echo -e "\n${BLUE}🔍 Test 10: Environment Switching${NC}"
    
    # Test environment manager switching capability
    if [[ -f "environment-manager.sh" ]]; then
        # Test setup command
        if ./environment-manager.sh setup local >/dev/null 2>&1; then
            add_test_result "Environment setup command" "PASS" "Setup command works"
        else
            add_test_result "Environment setup command" "FAIL" "Setup command failed"
        fi
        
        # Test status command
        if ./environment-manager.sh status >/dev/null 2>&1; then
            add_test_result "Environment status command" "PASS" "Status command works"
        else
            add_test_result "Environment status command" "FAIL" "Status command failed"
        fi
    else
        add_test_result "Environment switching" "FAIL" "Environment manager not found"
    fi
}

# Generate test report
generate_test_report() {
    echo -e "\n${BLUE}📊 Test Results Summary${NC}"
    echo "========================"
    
    local total_tests=0
    local passed_tests=0
    local failed_tests=0
    
    for result in "${TEST_RESULTS[@]}"; do
        IFS='|' read -r status test_name message <<< "$result"
        ((total_tests++))
        if [[ "$status" == "PASS" ]]; then
            ((passed_tests++))
        else
            ((failed_tests++))
        fi
    done
    
    echo -e "Total Tests: ${BLUE}$total_tests${NC}"
    echo -e "Passed: ${GREEN}$passed_tests${NC}"
    echo -e "Failed: ${RED}$failed_tests${NC}"
    echo -e "Success Rate: $(( passed_tests * 100 / total_tests ))%"
    
    # Show failed tests
    if [[ $failed_tests -gt 0 ]]; then
        echo -e "\n${RED}❌ Failed Tests:${NC}"
        for result in "${TEST_RESULTS[@]}"; do
            IFS='|' read -r status test_name message <<< "$result"
            if [[ "$status" == "FAIL" ]]; then
                echo -e "  • $test_name: $message"
            fi
        done
    fi
    
    # Overall result
    echo -e "\n${BLUE}📋 Overall Result:${NC}"
    if [[ $failed_tests -eq 0 ]]; then
        echo -e "${GREEN}🎉 All environment integration tests passed!${NC}"
        echo -e "${GREEN}✅ JobGenie is ready for environment-based deployment${NC}"
        return 0
    else
        echo -e "${YELLOW}⚠️ Some tests failed. Please review the issues above.${NC}"
        return 1
    fi
}

# Main test execution
main() {
    # Trap to ensure cleanup
    trap cleanup_test_environment EXIT
    
    # Setup
    setup_test_environment
    
    # Run all tests
    test_env_file_creation
    test_env_variable_parsing
    test_backend_env_loading
    test_agent_env_loading
    test_docker_compose_env
    test_env_variable_substitution
    test_frontend_build_args
    test_configuration_validation
    test_service_health
    test_environment_switching
    
    # Generate report
    generate_test_report
}

# Run main function
main "$@" 