#!/bin/bash

# JobGenie Environment Manager
# ============================
# Script to manage environment configurations across local, staging, and production

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
ENVIRONMENTS=("local" "staging" "production")
SERVICES=("frontend" "backend" "agent")

echo -e "${BLUE}🌍 JobGenie Environment Manager${NC}"
echo "================================="

# Display usage
show_usage() {
    echo "Usage: $0 <command> [environment] [service]"
    echo ""
    echo "Commands:"
    echo "  setup     - Set up environment files from templates"
    echo "  switch    - Switch to a specific environment"
    echo "  validate  - Validate environment configuration"
    echo "  backup    - Backup current environment files"
    echo "  restore   - Restore environment files from backup"
    echo "  status    - Show current environment status"
    echo ""
    echo "Environments: ${ENVIRONMENTS[*]}"
    echo "Services: ${SERVICES[*]}"
    echo ""
    echo "Examples:"
    echo "  $0 setup local"
    echo "  $0 switch production"
    echo "  $0 validate backend"
    echo "  $0 status"
}

# Validate environment name
validate_environment() {
    local env=$1
    for valid_env in "${ENVIRONMENTS[@]}"; do
        if [[ "$env" == "$valid_env" ]]; then
            return 0
        fi
    done
    echo -e "${RED}❌ Invalid environment: $env${NC}"
    echo "Valid environments: ${ENVIRONMENTS[*]}"
    exit 1
}

# Validate service name
validate_service() {
    local service=$1
    for valid_service in "${SERVICES[@]}"; do
        if [[ "$service" == "$valid_service" ]]; then
            return 0
        fi
    done
    echo -e "${RED}❌ Invalid service: $service${NC}"
    echo "Valid services: ${SERVICES[*]}"
    exit 1
}

# Setup environment files from templates
setup_environment() {
    local environment=${1:-local}
    validate_environment "$environment"
    
    echo -e "${BLUE}🔧 Setting up $environment environment${NC}"
    
    # Create environment files for each service
    for service in "${SERVICES[@]}"; do
        echo -e "${YELLOW}Setting up $service environment...${NC}"
        
        local template_file="$service/env.example"
        local env_file="$service/.env"
        local env_template="$service/.env.$environment"
        
        if [[ -f "$template_file" ]]; then
            # Use environment-specific template if it exists
            if [[ -f "$env_template" ]]; then
                cp "$env_template" "$env_file"
                echo -e "  ${GREEN}✅ Created $env_file from $env_template${NC}"
            else
                cp "$template_file" "$env_file"
                echo -e "  ${GREEN}✅ Created $env_file from $template_file${NC}"
            fi
        else
            echo -e "  ${YELLOW}⚠️  Template not found: $template_file${NC}"
        fi
    done
    
    # Create main .env file
    local main_template="env.template"
    local main_env=".env"
    local main_env_template=".env.$environment"
    
    if [[ -f "$main_env_template" ]]; then
        cp "$main_env_template" "$main_env"
        echo -e "${GREEN}✅ Created $main_env from $main_env_template${NC}"
    elif [[ -f "$main_template" ]]; then
        cp "$main_template" "$main_env"
        echo -e "${GREEN}✅ Created $main_env from $main_template${NC}"
    fi
    
    echo -e "\n${GREEN}🎉 Environment setup completed!${NC}"
    echo -e "${YELLOW}⚠️  Please edit the .env files with your actual configuration values${NC}"
}

# Switch to specific environment
switch_environment() {
    local environment=$1
    validate_environment "$environment"
    
    echo -e "${BLUE}🔄 Switching to $environment environment${NC}"
    
    # Backup current environment
    backup_environment "auto-backup-$(date +%Y%m%d-%H%M%S)"
    
    # Switch each service
    for service in "${SERVICES[@]}"; do
        local env_file="$service/.env"
        local env_template="$service/.env.$environment"
        
        if [[ -f "$env_template" ]]; then
            cp "$env_template" "$env_file"
            echo -e "  ${GREEN}✅ Switched $service to $environment${NC}"
        else
            echo -e "  ${YELLOW}⚠️  Environment template not found: $env_template${NC}"
        fi
    done
    
    # Switch main environment
    local main_env=".env"
    local main_env_template=".env.$environment"
    
    if [[ -f "$main_env_template" ]]; then
        cp "$main_env_template" "$main_env"
        echo -e "${GREEN}✅ Switched main environment to $environment${NC}"
    fi
    
    echo -e "\n${GREEN}🎉 Environment switch completed!${NC}"
}

# Validate environment configuration
validate_environment_config() {
    local service=${1:-all}
    
    echo -e "${BLUE}🔍 Validating environment configuration${NC}"
    
    local validation_errors=0
    
    if [[ "$service" == "all" ]]; then
        services_to_check=("${SERVICES[@]}")
    else
        validate_service "$service"
        services_to_check=("$service")
    fi
    
    for svc in "${services_to_check[@]}"; do
        echo -e "\n${YELLOW}Checking $svc environment...${NC}"
        
        local env_file="$svc/.env"
        
        if [[ ! -f "$env_file" ]]; then
            echo -e "  ${RED}❌ Environment file not found: $env_file${NC}"
            ((validation_errors++))
            continue
        fi
        
        # Check for required variables based on service
        case $svc in
            "frontend")
                required_vars=("VITE_API_BASE_URL" "VITE_APP_NAME")
                ;;
            "backend")
                required_vars=("DATABASE_URL" "REDIS_URL" "SECRET_KEY" "OPENAI_API_KEY")
                ;;
            "agent")
                required_vars=("OPENAI_API_KEY" "REDIS_URL")
                ;;
        esac
        
        for var in "${required_vars[@]}"; do
            if grep -q "^$var=" "$env_file" && ! grep -q "^$var=$\|^$var=your_\|^$var=sk-your" "$env_file"; then
                echo -e "  ${GREEN}✅ $var is configured${NC}"
            else
                echo -e "  ${RED}❌ $var is missing or using default value${NC}"
                ((validation_errors++))
            fi
        done
    done
    
    # Check main .env file
    echo -e "\n${YELLOW}Checking main environment...${NC}"
    if [[ -f ".env" ]]; then
        main_required_vars=("POSTGRES_PASSWORD" "REDIS_PASSWORD" "SECRET_KEY")
        for var in "${main_required_vars[@]}"; do
            if grep -q "^$var=" ".env" && ! grep -q "^$var=$\|^$var=your_\|^$var=securepassword" ".env"; then
                echo -e "  ${GREEN}✅ $var is configured${NC}"
            else
                echo -e "  ${RED}❌ $var is missing or using default value${NC}"
                ((validation_errors++))
            fi
        done
    else
        echo -e "  ${RED}❌ Main .env file not found${NC}"
        ((validation_errors++))
    fi
    
    echo -e "\n${BLUE}📊 Validation Summary:${NC}"
    if [[ $validation_errors -eq 0 ]]; then
        echo -e "${GREEN}🎉 All environment configurations are valid!${NC}"
        return 0
    else
        echo -e "${RED}❌ Found $validation_errors validation errors${NC}"
        echo -e "${YELLOW}💡 Run 'setup' command to create missing files${NC}"
        return 1
    fi
}

# Backup environment files
backup_environment() {
    local backup_name=${1:-backup-$(date +%Y%m%d-%H%M%S)}
    local backup_dir="backups/env/$backup_name"
    
    echo -e "${BLUE}💾 Creating environment backup: $backup_name${NC}"
    
    mkdir -p "$backup_dir"
    
    # Backup service environment files
    for service in "${SERVICES[@]}"; do
        if [[ -f "$service/.env" ]]; then
            cp "$service/.env" "$backup_dir/$service.env"
            echo -e "  ${GREEN}✅ Backed up $service/.env${NC}"
        fi
    done
    
    # Backup main environment file
    if [[ -f ".env" ]]; then
        cp ".env" "$backup_dir/main.env"
        echo -e "  ${GREEN}✅ Backed up .env${NC}"
    fi
    
    echo -e "${GREEN}🎉 Backup created: $backup_dir${NC}"
}

# Restore environment files from backup
restore_environment() {
    local backup_name=$1
    
    if [[ -z "$backup_name" ]]; then
        echo -e "${YELLOW}Available backups:${NC}"
        ls -la backups/env/ 2>/dev/null || echo "No backups found"
        return 1
    fi
    
    local backup_dir="backups/env/$backup_name"
    
    if [[ ! -d "$backup_dir" ]]; then
        echo -e "${RED}❌ Backup not found: $backup_dir${NC}"
        return 1
    fi
    
    echo -e "${BLUE}📥 Restoring environment from backup: $backup_name${NC}"
    
    # Restore service environment files
    for service in "${SERVICES[@]}"; do
        if [[ -f "$backup_dir/$service.env" ]]; then
            cp "$backup_dir/$service.env" "$service/.env"
            echo -e "  ${GREEN}✅ Restored $service/.env${NC}"
        fi
    done
    
    # Restore main environment file
    if [[ -f "$backup_dir/main.env" ]]; then
        cp "$backup_dir/main.env" ".env"
        echo -e "  ${GREEN}✅ Restored .env${NC}"
    fi
    
    echo -e "${GREEN}🎉 Restore completed!${NC}"
}

# Show environment status
show_status() {
    echo -e "${BLUE}📋 Environment Status${NC}"
    echo "===================="
    
    # Show current environment files
    for service in "${SERVICES[@]}"; do
        echo -e "\n${YELLOW}$service:${NC}"
        if [[ -f "$service/.env" ]]; then
            echo -e "  ${GREEN}✅ .env file exists${NC}"
            
            # Try to determine environment from file content
            if [[ -f "$service/.env" ]]; then
                local env_type="unknown"
                if grep -q "localhost" "$service/.env"; then
                    env_type="local"
                elif grep -q "staging" "$service/.env"; then
                    env_type="staging"
                elif grep -q "production" "$service/.env"; then
                    env_type="production"
                fi
                echo -e "  Environment: $env_type"
            fi
        else
            echo -e "  ${RED}❌ .env file missing${NC}"
        fi
    done
    
    echo -e "\n${YELLOW}Main:${NC}"
    if [[ -f ".env" ]]; then
        echo -e "  ${GREEN}✅ .env file exists${NC}"
        local main_env_type="unknown"
        if grep -q "development" ".env"; then
            main_env_type="development"
        elif grep -q "staging" ".env"; then
            main_env_type="staging"
        elif grep -q "production" ".env"; then
            main_env_type="production"
        fi
        echo -e "  Environment: $main_env_type"
    else
        echo -e "  ${RED}❌ .env file missing${NC}"
    fi
    
    # Show available backups
    echo -e "\n${YELLOW}Available Backups:${NC}"
    if [[ -d "backups/env" ]]; then
        ls -la backups/env/ | tail -n +2 | while read -r line; do
            echo "  $line"
        done
    else
        echo "  No backups found"
    fi
}

# Main command processing
case "${1:-}" in
    "setup")
        setup_environment "$2"
        ;;
    "switch")
        if [[ -z "$2" ]]; then
            echo -e "${RED}❌ Environment required for switch command${NC}"
            show_usage
            exit 1
        fi
        switch_environment "$2"
        ;;
    "validate")
        validate_environment_config "$2"
        ;;
    "backup")
        backup_environment "$2"
        ;;
    "restore")
        if [[ -z "$2" ]]; then
            echo -e "${RED}❌ Backup name required for restore command${NC}"
            show_usage
            exit 1
        fi
        restore_environment "$2"
        ;;
    "status")
        show_status
        ;;
    "help"|"-h"|"--help")
        show_usage
        ;;
    *)
        echo -e "${RED}❌ Unknown command: ${1:-}${NC}"
        show_usage
        exit 1
        ;;
esac 