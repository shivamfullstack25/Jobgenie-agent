#!/bin/bash

# JobGenie Deployment Script
# Easy management of the complete Docker stack

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"
PROJECT_NAME="jobgenie"

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
}

# Function to check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed"
        exit 1
    fi
    
    # Check environment file
    if [ ! -f "$ENV_FILE" ]; then
        warn "Environment file not found. Creating from example..."
        if [ -f ".env.example" ]; then
            cp .env.example .env
            warn "Please edit .env file with your configuration"
        else
            error "No .env.example file found"
            exit 1
        fi
    fi
    
    # Check OpenAI API key
    if ! grep -q "OPENAI_API_KEY=" "$ENV_FILE" || grep -q "OPENAI_API_KEY=$" "$ENV_FILE"; then
        warn "OpenAI API key not set in .env file"
        warn "AI features will not work without it"
    fi
    
    log "Prerequisites check completed"
}

# Function to validate environment
validate_environment() {
    log "Validating environment configuration..."
    
    # Source environment file
    source .env 2>/dev/null || true
    
    # Required variables
    required_vars=("POSTGRES_PASSWORD" "REDIS_PASSWORD" "SECRET_KEY")
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            error "Required environment variable $var is not set"
            exit 1
        fi
    done
    
    # Check password complexity
    if [ ${#POSTGRES_PASSWORD} -lt 8 ]; then
        warn "POSTGRES_PASSWORD should be at least 8 characters"
    fi
    
    if [ ${#SECRET_KEY} -lt 32 ]; then
        warn "SECRET_KEY should be at least 32 characters"
    fi
    
    log "Environment validation completed"
}

# Function to start services
start_services() {
    local profile=${1:-""}
    local build_flag=${2:-""}
    
    log "Starting JobGenie services..."
    
    if [ -n "$profile" ]; then
        log "Using profile: $profile"
        profile_flag="--profile $profile"
    else
        profile_flag=""
    fi
    
    if [ "$build_flag" == "--build" ]; then
        log "Building containers..."
        docker-compose $profile_flag build
    fi
    
    # Start services
    docker-compose $profile_flag up -d
    
    log "Services started successfully"
}

# Function to stop services
stop_services() {
    log "Stopping JobGenie services..."
    docker-compose down
    log "Services stopped"
}

# Function to restart services
restart_services() {
    log "Restarting JobGenie services..."
    docker-compose restart
    log "Services restarted"
}

# Function to show status
show_status() {
    log "JobGenie Stack Status:"
    echo ""
    
    # Show running containers
    docker-compose ps
    echo ""
    
    # Show resource usage
    echo "Resource Usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"
    echo ""
    
    # Health checks
    log "Health Checks:"
    
    # Backend health
    if curl -f http://localhost:8000/health &>/dev/null; then
        echo -e "✅ Backend: ${GREEN}Healthy${NC}"
    else
        echo -e "❌ Backend: ${RED}Unhealthy${NC}"
    fi
    
    # Frontend health
    if curl -f http://localhost:3000/health &>/dev/null; then
        echo -e "✅ Frontend: ${GREEN}Healthy${NC}"
    else
        echo -e "❌ Frontend: ${RED}Unhealthy${NC}"
    fi
    
    # AI Agent health
    if curl -f http://localhost:8001/health &>/dev/null; then
        echo -e "✅ AI Agent: ${GREEN}Healthy${NC}"
    else
        echo -e "❌ AI Agent: ${RED}Unhealthy${NC}"
    fi
}

# Function to show logs
show_logs() {
    local service=${1:-""}
    local follow=${2:-""}
    
    if [ -n "$service" ]; then
        log "Showing logs for $service..."
        if [ "$follow" == "-f" ]; then
            docker-compose logs -f "$service"
        else
            docker-compose logs --tail=100 "$service"
        fi
    else
        log "Showing all service logs..."
        if [ "$follow" == "-f" ]; then
            docker-compose logs -f
        else
            docker-compose logs --tail=50
        fi
    fi
}

# Function to backup data
backup_data() {
    local backup_dir="backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"
    
    log "Creating backup in $backup_dir..."
    
    # Database backup
    log "Backing up PostgreSQL database..."
    docker-compose exec -T postgres pg_dump -U "${POSTGRES_USER:-jobgenie_user}" "${POSTGRES_DB:-jobgenie_db}" > "$backup_dir/database.sql"
    
    # Redis backup
    log "Backing up Redis data..."
    docker-compose exec redis redis-cli BGSAVE
    docker cp "$(docker-compose ps -q redis):/data/dump.rdb" "$backup_dir/redis.rdb"
    
    # Application data
    log "Backing up application storage..."
    docker run --rm \
        -v jobgenie_backend_storage:/data \
        -v "$(pwd)/$backup_dir":/backup \
        alpine tar czf /backup/backend_storage.tar.gz /data
    
    log "Backup completed: $backup_dir"
}

# Function to restore data
restore_data() {
    local backup_dir=$1
    
    if [ -z "$backup_dir" ] || [ ! -d "$backup_dir" ]; then
        error "Backup directory not specified or doesn't exist"
        exit 1
    fi
    
    log "Restoring data from $backup_dir..."
    
    # Database restore
    if [ -f "$backup_dir/database.sql" ]; then
        log "Restoring PostgreSQL database..."
        docker-compose exec -T postgres psql -U "${POSTGRES_USER:-jobgenie_user}" "${POSTGRES_DB:-jobgenie_db}" < "$backup_dir/database.sql"
    fi
    
    # Redis restore
    if [ -f "$backup_dir/redis.rdb" ]; then
        log "Restoring Redis data..."
        docker-compose stop redis
        docker cp "$backup_dir/redis.rdb" "$(docker-compose ps -q redis):/data/dump.rdb"
        docker-compose start redis
    fi
    
    # Application data restore
    if [ -f "$backup_dir/backend_storage.tar.gz" ]; then
        log "Restoring application storage..."
        docker run --rm \
            -v jobgenie_backend_storage:/data \
            -v "$(pwd)/$backup_dir":/backup \
            alpine tar xzf /backup/backend_storage.tar.gz -C /
    fi
    
    log "Restore completed"
}

# Function to update stack
update_stack() {
    log "Updating JobGenie stack..."
    
    # Pull latest images
    log "Pulling latest base images..."
    docker-compose pull
    
    # Rebuild custom images
    log "Rebuilding custom images..."
    docker-compose build --no-cache
    
    # Restart services
    log "Restarting services..."
    docker-compose up -d
    
    log "Stack updated successfully"
}

# Function to clean up
cleanup() {
    log "Cleaning up Docker resources..."
    
    # Stop services
    docker-compose down
    
    # Remove unused images
    docker image prune -f
    
    # Remove unused volumes (with confirmation)
    read -p "Remove unused volumes? This will delete data not in use. (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker volume prune -f
    fi
    
    # Remove unused networks
    docker network prune -f
    
    log "Cleanup completed"
}

# Function to show help
show_help() {
    echo "JobGenie Deployment Script"
    echo ""
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  start [PROFILE] [--build]  Start services (optionally with profile and build)"
    echo "  stop                       Stop all services"
    echo "  restart                    Restart all services"
    echo "  status                     Show service status and health"
    echo "  logs [SERVICE] [-f]        Show logs (optionally for specific service, -f to follow)"
    echo "  backup                     Create backup of data"
    echo "  restore [BACKUP_DIR]       Restore data from backup"
    echo "  update                     Update stack to latest versions"
    echo "  cleanup                    Clean up unused Docker resources"
    echo "  help                       Show this help message"
    echo ""
    echo "Profiles:"
    echo "  development               Start with development overrides"
    echo "  production                Start with production configurations"
    echo "  monitoring                Start with monitoring services"
    echo ""
    echo "Examples:"
    echo "  $0 start                   # Start all services"
    echo "  $0 start development       # Start with development profile"
    echo "  $0 start production --build # Start production with rebuild"
    echo "  $0 logs backend -f         # Follow backend logs"
    echo "  $0 backup                  # Create backup"
    echo "  $0 restore backups/20231201_120000  # Restore from backup"
}

# Main script logic
main() {
    local command=${1:-"help"}
    
    case $command in
        "start")
            check_prerequisites
            validate_environment
            start_services "$2" "$3"
            echo ""
            show_status
            echo ""
            log "🎉 JobGenie is ready!"
            echo "Frontend: http://localhost:3000"
            echo "Backend API: http://localhost:8000/docs"
            echo "AI Agent: http://localhost:8001/health"
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            restart_services
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs "$2" "$3"
            ;;
        "backup")
            backup_data
            ;;
        "restore")
            restore_data "$2"
            ;;
        "update")
            update_stack
            ;;
        "cleanup")
            cleanup
            ;;
        "help"|"--help"|"-h")
            show_help
            ;;
        *)
            error "Unknown command: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@" 