#!/bin/bash

# JobGenie Full Stack Deployment Script
# ====================================
# Production-ready deployment of JobGenie microservice platform

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="jobgenie"
COMPOSE_FILE="docker-compose.new.yml"

# Default environment values
DEFAULT_POSTGRES_PASSWORD="securepassword123"
DEFAULT_SECRET_KEY="your-super-secret-jwt-key-change-in-production"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Banner
echo -e "${BLUE}"
echo "=============================================="
echo "         JobGenie Full Stack Deployment      "
echo "=============================================="
echo -e "${NC}"

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if Docker is running
    if ! docker info &> /dev/null; then
        log_error "Docker is not running. Please start Docker first."
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Environment setup
setup_environment() {
    log_info "Setting up environment..."
    
    # Create .env file if it doesn't exist
    if [ ! -f .env ]; then
        log_info "Creating .env file..."
        cat > .env << EOF
# JobGenie Environment Configuration
# =================================

# Database
POSTGRES_USER=jobgenie_user
POSTGRES_PASSWORD=${DEFAULT_POSTGRES_PASSWORD}
POSTGRES_DB=jobgenie_db
POSTGRES_PORT=5432

# Redis
REDIS_PORT=6379

# Services
BACKEND_PORT=8000
AGENT_PORT=9000
FRONTEND_PORT=3000

# Security
SECRET_KEY=${DEFAULT_SECRET_KEY}

# AI Configuration (REQUIRED)
OPENAI_API_KEY=your-openai-api-key-here

# Environment
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Optional Services
PGADMIN_EMAIL=admin@jobgenie.local
PGADMIN_PASSWORD=admin123
PGADMIN_PORT=5050

# Feature Flags
ENABLE_AUTO_APPLY=true
ENABLE_ANALYTICS=true
ENABLE_REALTIME_NOTIFICATIONS=true
LANGCHAIN_VERBOSE=false
CREWAI_VERBOSE=true
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_TIMEOUT=30000
EOF
        log_warning "Created .env file with defaults. Please update OPENAI_API_KEY!"
    else
        log_info ".env file already exists"
    fi
    
    # Check if OPENAI_API_KEY is set
    source .env
    if [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
        log_warning "OPENAI_API_KEY is not set! The AI agent will not work properly."
        read -p "Enter your OpenAI API key (or press Enter to continue): " api_key
        if [ -n "$api_key" ]; then
            sed -i "s/OPENAI_API_KEY=.*/OPENAI_API_KEY=$api_key/" .env
            log_success "OpenAI API key updated"
        fi
    fi
}

# Build services
build_services() {
    log_info "Building Docker images..."
    
    # Build all services
    docker-compose -f $COMPOSE_FILE build --parallel
    
    log_success "All services built successfully"
}

# Deploy services
deploy_services() {
    log_info "Starting JobGenie services..."
    
    # Start core services first
    log_info "Starting database and cache services..."
    docker-compose -f $COMPOSE_FILE up -d postgres redis
    
    # Wait for database to be ready
    log_info "Waiting for database to be ready..."
    sleep 10
    
    # Start agent service
    log_info "Starting AI agent service..."
    docker-compose -f $COMPOSE_FILE up -d agent
    
    # Wait for agent to be ready
    log_info "Waiting for agent service to be ready..."
    sleep 15
    
    # Start backend service
    log_info "Starting backend API service..."
    docker-compose -f $COMPOSE_FILE up -d backend
    
    # Wait for backend to be ready
    log_info "Waiting for backend to be ready..."
    sleep 10
    
    # Start frontend service
    log_info "Starting frontend service..."
    docker-compose -f $COMPOSE_FILE up -d frontend
    
    log_success "All services started successfully"
}

# Health checks
check_health() {
    log_info "Checking service health..."
    
    local max_attempts=30
    local attempt=1
    
    services=("postgres:5432" "redis:6379" "agent:9000" "backend:8000" "frontend:3000")
    
    for service in "${services[@]}"; do
        IFS=':' read -r name port <<< "$service"
        
        log_info "Checking $name service on port $port..."
        
        while [ $attempt -le $max_attempts ]; do
            if curl -f -s "http://localhost:$port/health" > /dev/null 2>&1 || nc -z localhost $port 2>/dev/null; then
                log_success "$name service is healthy"
                break
            fi
            
            if [ $attempt -eq $max_attempts ]; then
                log_warning "$name service is not responding after $max_attempts attempts"
                break
            fi
            
            sleep 2
            ((attempt++))
        done
        
        attempt=1
    done
}

# Show status
show_status() {
    echo -e "\n${GREEN}🎉 JobGenie Deployment Complete!${NC}\n"
    
    echo -e "${BLUE}Service URLs:${NC}"
    echo "  📱 Frontend:  http://localhost:3000"
    echo "  🚀 Backend:   http://localhost:8000"
    echo "  🤖 AI Agent:  http://localhost:9000"
    echo "  📊 Database:  localhost:5432"
    echo "  🔄 Redis:     localhost:6379"
    echo ""
    
    echo -e "${BLUE}API Documentation:${NC}"
    echo "  📖 Backend API Docs: http://localhost:8000/docs"
    echo "  🤖 Agent API Docs:   http://localhost:9000/docs"
    echo ""
    
    echo -e "${BLUE}Admin Tools:${NC}"
    echo "  🗄️  PgAdmin: http://localhost:5050 (run with --profile admin)"
    echo ""
    
    echo -e "${BLUE}Management Commands:${NC}"
    echo "  📊 View logs:    docker-compose -f $COMPOSE_FILE logs -f [service]"
    echo "  🔄 Restart:      docker-compose -f $COMPOSE_FILE restart [service]"
    echo "  🛑 Stop all:     docker-compose -f $COMPOSE_FILE down"
    echo "  🧹 Clean up:     docker-compose -f $COMPOSE_FILE down -v"
    echo ""
    
    echo -e "${YELLOW}Next Steps:${NC}"
    echo "  1. Open http://localhost:3000 to access JobGenie"
    echo "  2. Create an account and upload your resume"
    echo "  3. Try the AI chat feature to test agent integration"
    echo "  4. Check logs if any issues: docker-compose -f $COMPOSE_FILE logs"
    echo ""
}

# Test deployment
test_deployment() {
    log_info "Running deployment tests..."
    
    # Test frontend
    if curl -f -s http://localhost:3000 > /dev/null; then
        log_success "Frontend is accessible"
    else
        log_warning "Frontend is not accessible"
    fi
    
    # Test backend health
    if curl -f -s http://localhost:8000/health > /dev/null; then
        log_success "Backend is healthy"
    else
        log_warning "Backend is not healthy"
    fi
    
    # Test agent health
    if curl -f -s http://localhost:9000/health > /dev/null; then
        log_success "Agent service is healthy"
    else
        log_warning "Agent service is not healthy"
    fi
    
    # Test backend → agent communication
    log_info "Testing backend → agent communication..."
    response=$(curl -s -X POST http://localhost:8000/api/v1/chat/ \
        -H "Content-Type: application/json" \
        -d '{"message": "Hello"}' 2>/dev/null || echo "failed")
    
    if [[ "$response" != "failed" ]]; then
        log_success "Backend → Agent communication is working"
    else
        log_warning "Backend → Agent communication needs authentication or is not ready"
    fi
}

# Cleanup function
cleanup() {
    log_info "Cleaning up previous deployment..."
    docker-compose -f $COMPOSE_FILE down -v --remove-orphans 2>/dev/null || true
}

# Main execution
main() {
    case "${1:-deploy}" in
        "deploy")
            check_prerequisites
            setup_environment
            build_services
            deploy_services
            check_health
            test_deployment
            show_status
            ;;
        "build")
            check_prerequisites
            build_services
            ;;
        "start")
            deploy_services
            ;;
        "stop")
            log_info "Stopping JobGenie services..."
            docker-compose -f $COMPOSE_FILE down
            log_success "Services stopped"
            ;;
        "restart")
            log_info "Restarting JobGenie services..."
            docker-compose -f $COMPOSE_FILE restart
            log_success "Services restarted"
            ;;
        "clean")
            log_info "Cleaning up JobGenie deployment..."
            cleanup
            docker system prune -f
            log_success "Cleanup completed"
            ;;
        "logs")
            docker-compose -f $COMPOSE_FILE logs -f "${2:-}"
            ;;
        "status")
            docker-compose -f $COMPOSE_FILE ps
            ;;
        "help")
            echo "Usage: $0 [command]"
            echo ""
            echo "Commands:"
            echo "  deploy   - Full deployment (default)"
            echo "  build    - Build Docker images only"
            echo "  start    - Start services"
            echo "  stop     - Stop services"
            echo "  restart  - Restart services"
            echo "  clean    - Clean up everything"
            echo "  logs     - View logs"
            echo "  status   - View service status"
            echo "  help     - Show this help"
            ;;
        *)
            log_error "Unknown command: $1"
            echo "Run '$0 help' for usage information"
            exit 1
            ;;
    esac
}

# Run main function
main "$@" 