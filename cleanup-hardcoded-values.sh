#!/bin/bash

# JobGenie Hardcoded Values Cleanup Script
# Scans the project for any remaining hardcoded configuration values

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔍 JobGenie Hardcoded Values Cleanup${NC}"
echo "===================================="

# Directories to scan
SOURCE_DIRS=("frontend/src" "backend/app" "agent/app")
CONFIG_FILES=("docker-compose.yml" "*.env.example" "*.env.template")

# Patterns to search for
HARDCODED_PATTERNS=(
    "localhost:8000"
    "localhost:3000" 
    "localhost:9000"
    "localhost:5432"
    "localhost:6379"
    "sk-[a-zA-Z0-9]+"
    "securepassword123"
    "agent-secret-key-12345"
    "your-super-secret-jwt-key"
    "your-openai-api-key"
    "jobgenie_user"
    "redis://redis:6379"
    "postgresql://.*@"
    "api_key.*=.*[\"'][^\"']*[\"']"
    "password.*=.*[\"'][^\"']*[\"']"
    "secret.*=.*[\"'][^\"']*[\"']"
)

# Files to exclude from scanning
EXCLUDE_PATTERNS=(
    "*/node_modules/*"
    "*/dist/*"
    "*/build/*"
    "*/.git/*"
    "*/logs/*"
    "*/tmp/*"
    "*/temp/*"
    "*/.env"
    "*/package-lock.json"
    "*/yarn.lock"
    "*cleanup-hardcoded-values.sh"
    "*test-*.sh"
    "*setup-env.sh"
    "README*.md"
    "DEPLOY*.md"
)

# Function to check if file should be excluded
should_exclude() {
    local file=$1
    for pattern in "${EXCLUDE_PATTERNS[@]}"; do
        if [[ $file == $pattern ]]; then
            return 0
        fi
    done
    return 1
}

# Function to scan for hardcoded values
scan_hardcoded_values() {
    local issues_found=0
    
    echo -e "\n${BLUE}🔎 Scanning source code for hardcoded values...${NC}"
    
    for dir in "${SOURCE_DIRS[@]}"; do
        if [ -d "$dir" ]; then
            echo -e "\n${YELLOW}📁 Scanning $dir${NC}"
            
            while IFS= read -r -d '' file; do
                if should_exclude "$file"; then
                    continue
                fi
                
                for pattern in "${HARDCODED_PATTERNS[@]}"; do
                    if grep -qE "$pattern" "$file" 2>/dev/null; then
                        matches=$(grep -nE "$pattern" "$file" 2>/dev/null || true)
                        if [ ! -z "$matches" ]; then
                            echo -e "${RED}❌ Found hardcoded value in $file:${NC}"
                            echo "$matches" | head -3
                            echo ""
                            issues_found=$((issues_found + 1))
                        fi
                    fi
                done
            done < <(find "$dir" -type f \( -name "*.py" -o -name "*.ts" -o -name "*.tsx" -o -name "*.js" -o -name "*.jsx" -o -name "*.json" \) -print0)
        else
            echo -e "${YELLOW}⚠️  Directory $dir not found${NC}"
        fi
    done
    
    return $issues_found
}

# Function to scan configuration files
scan_config_files() {
    local issues_found=0
    
    echo -e "\n${BLUE}🔧 Scanning configuration files...${NC}"
    
    # Check docker-compose files
    for file in docker-compose*.yml; do
        if [ -f "$file" ]; then
            echo -e "\n${YELLOW}📄 Checking $file${NC}"
            
            # Look for hardcoded URLs and credentials
            if grep -qE "(localhost:|127\.0\.0\.1:|http://[^$])" "$file"; then
                echo -e "${RED}❌ Found hardcoded URLs in $file:${NC}"
                grep -nE "(localhost:|127\.0\.0\.1:|http://[^$])" "$file"
                issues_found=$((issues_found + 1))
            fi
            
            # Look for hardcoded passwords/secrets
            if grep -qE "(password|secret|key).*:.*[^$]" "$file" | grep -v "\${"; then
                echo -e "${RED}❌ Found hardcoded secrets in $file:${NC}"
                grep -nE "(password|secret|key).*:.*[^$]" "$file" | grep -v "\${" || true
                issues_found=$((issues_found + 1))
            fi
        fi
    done
    
    return $issues_found
}

# Function to validate environment files
validate_env_files() {
    echo -e "\n${BLUE}📋 Validating environment files...${NC}"
    
    local env_files=("frontend/.env.example" "backend/.env.example" "agent/.env.example" ".env.template")
    
    for env_file in "${env_files[@]}"; do
        if [ -f "$env_file" ]; then
            echo -e "\n${YELLOW}✅ Found $env_file${NC}"
            
            # Check for placeholder values
            if grep -qE "(your-.*-here|change-.*-production|example\.com)" "$env_file"; then
                echo -e "${GREEN}✅ Contains placeholder values (good)${NC}"
            else
                echo -e "${YELLOW}⚠️  May contain real values instead of placeholders${NC}"
            fi
            
            # Count variables
            var_count=$(grep -cE "^[A-Z_]+=.*" "$env_file" || echo "0")
            echo -e "${BLUE}   Variables: $var_count${NC}"
        else
            echo -e "${RED}❌ Missing $env_file${NC}"
        fi
    done
}

# Function to check for test data
check_test_data() {
    echo -e "\n${BLUE}🧪 Checking for test/mock data...${NC}"
    
    # Look for common test data patterns
    test_patterns=(
        "test@example\.com"
        "John Doe"
        "Jane Smith"
        "Test User"
        "mock.*data"
        "sample.*data"
        "demo.*data"
        "TODO.*implement"
        "FIXME"
        "XXX"
    )
    
    local test_files_found=0
    
    for dir in "${SOURCE_DIRS[@]}"; do
        if [ -d "$dir" ]; then
            for pattern in "${test_patterns[@]}"; do
                matches=$(find "$dir" -type f \( -name "*.py" -o -name "*.ts" -o -name "*.tsx" \) -exec grep -l "$pattern" {} \; 2>/dev/null || true)
                if [ ! -z "$matches" ]; then
                    echo -e "${YELLOW}⚠️  Found test/mock data pattern '$pattern' in:${NC}"
                    echo "$matches"
                    test_files_found=$((test_files_found + 1))
                fi
            done
        fi
    done
    
    if [ $test_files_found -eq 0 ]; then
        echo -e "${GREEN}✅ No obvious test data found${NC}"
    fi
}

# Function to check environment variable usage
check_env_usage() {
    echo -e "\n${BLUE}🌐 Checking environment variable usage...${NC}"
    
    # Frontend: should use import.meta.env.VITE_*
    echo -e "\n${YELLOW}Frontend environment usage:${NC}"
    if [ -d "frontend/src" ]; then
        vite_vars=$(find frontend/src -name "*.ts" -o -name "*.tsx" -exec grep -ho "import\.meta\.env\.VITE_[A-Z_]*" {} \; 2>/dev/null | sort -u || true)
        if [ ! -z "$vite_vars" ]; then
            echo "$vite_vars" | sed 's/^/  /'
        else
            echo -e "${RED}❌ No VITE environment variables found${NC}"
        fi
    fi
    
    # Backend: should use settings.*
    echo -e "\n${YELLOW}Backend environment usage:${NC}"
    if [ -d "backend/app" ]; then
        settings_vars=$(find backend/app -name "*.py" -exec grep -ho "settings\.[a-z_]*" {} \; 2>/dev/null | sort -u | head -20 || true)
        if [ ! -z "$settings_vars" ]; then
            echo "$settings_vars" | sed 's/^/  /'
        else
            echo -e "${RED}❌ No settings usage found${NC}"
        fi
    fi
    
    # Agent: should use settings.*
    echo -e "\n${YELLOW}Agent environment usage:${NC}"
    if [ -d "agent/app" ]; then
        agent_settings=$(find agent/app -name "*.py" -exec grep -ho "settings\.[a-z_]*" {} \; 2>/dev/null | sort -u | head -20 || true)
        if [ ! -z "$agent_settings" ]; then
            echo "$agent_settings" | sed 's/^/  /'
        else
            echo -e "${RED}❌ No agent settings usage found${NC}"
        fi
    fi
}

# Main execution
main() {
    local total_issues=0
    
    # Run all checks
    scan_hardcoded_values
    hardcoded_issues=$?
    total_issues=$((total_issues + hardcoded_issues))
    
    scan_config_files  
    config_issues=$?
    total_issues=$((total_issues + config_issues))
    
    validate_env_files
    check_test_data
    check_env_usage
    
    # Summary
    echo -e "\n${BLUE}📊 Cleanup Summary${NC}"
    echo "=================="
    
    if [ $total_issues -eq 0 ]; then
        echo -e "${GREEN}🎉 No hardcoded values found! Environment integration is complete.${NC}"
        echo -e "${GREEN}✅ All services are properly configured to use environment variables.${NC}"
    else
        echo -e "${RED}❌ Found $total_issues potential issues with hardcoded values.${NC}"
        echo -e "${YELLOW}💡 Please review and replace hardcoded values with environment variables.${NC}"
    fi
    
    echo ""
    echo -e "${BLUE}🔧 Next Steps:${NC}"
    echo "1. Review any flagged files and replace hardcoded values"
    echo "2. Ensure all services load configuration from .env files"
    echo "3. Test with different environment configurations"
    echo "4. Verify Docker builds pass environment variables correctly"
    
    return $total_issues
}

# Run the cleanup check
main 