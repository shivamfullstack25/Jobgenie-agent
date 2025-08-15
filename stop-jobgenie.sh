#!/bin/bash

# JobGenie Full Stack Cleanup Script
# ==================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🛑 Stopping JobGenie Full Stack${NC}"
echo "================================="

# Configuration
COMPOSE_FILE="docker-compose.yml"

# Parse command line arguments
REMOVE_VOLUMES=false
REMOVE_IMAGES=false
REMOVE_NETWORK=false
FORCE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --volumes|-v)
            REMOVE_VOLUMES=true
            shift
            ;;
        --images|-i)
            REMOVE_IMAGES=true
            shift
            ;;
        --network|-n)
            REMOVE_NETWORK=true
            shift
            ;;
        --all|-a)
            REMOVE_VOLUMES=true
            REMOVE_IMAGES=true
            REMOVE_NETWORK=true
            shift
            ;;
        --force|-f)
            FORCE=true
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  -v, --volumes    Remove persistent volumes (data will be lost!)"
            echo "  -i, --images     Remove built images"
            echo "  -n, --network    Remove Docker network"
            echo "  -a, --all        Remove everything (volumes, images, network)"
            echo "  -f, --force      Skip confirmation prompts"
            echo "  -h, --help       Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                    # Stop containers only"
            echo "  $0 --volumes          # Stop and remove volumes"
            echo "  $0 --all --force      # Remove everything without confirmation"
            exit 0
            ;;
        *)
            echo -e "${RED}❌ Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Check if docker-compose file exists
if [ ! -f "$COMPOSE_FILE" ]; then
    echo -e "${RED}❌ $COMPOSE_FILE not found!${NC}"
    exit 1
fi

# Warning for destructive operations
if [ "$REMOVE_VOLUMES" = true ] && [ "$FORCE" = false ]; then
    echo -e "${YELLOW}⚠️  WARNING: This will remove persistent volumes!${NC}"
    echo "   All database data and uploaded files will be lost."
    echo ""
    read -p "Are you sure you want to continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${BLUE}ℹ️  Operation cancelled${NC}"
        exit 0
    fi
fi

# Stop all services
echo -e "${BLUE}🛑 Stopping all containers...${NC}"
if docker-compose -f "$COMPOSE_FILE" down --remove-orphans; then
    echo -e "${GREEN}✅ Containers stopped${NC}"
else
    echo -e "${YELLOW}⚠️  Some containers may not have been running${NC}"
fi

# Remove volumes if requested
if [ "$REMOVE_VOLUMES" = true ]; then
    echo -e "${BLUE}🗑️  Removing persistent volumes...${NC}"
    
    volumes=("jobgenie_postgres_data" "jobgenie_redis_data" "jobgenie_playwright_cache")
    
    for volume in "${volumes[@]}"; do
        if docker volume ls -q | grep -q "^${volume}$"; then
            if docker volume rm "$volume" 2>/dev/null; then
                echo -e "  ${GREEN}✅ Removed volume: $volume${NC}"
            else
                echo -e "  ${YELLOW}⚠️  Could not remove volume: $volume (may be in use)${NC}"
            fi
        else
            echo -e "  ${BLUE}ℹ️  Volume not found: $volume${NC}"
        fi
    done
    
    # Remove any unnamed volumes
    if docker volume prune -f >/dev/null 2>&1; then
        echo -e "  ${GREEN}✅ Cleaned up unnamed volumes${NC}"
    fi
fi

# Remove images if requested
if [ "$REMOVE_IMAGES" = true ]; then
    echo -e "${BLUE}🗑️  Removing built images...${NC}"
    
    images=("jobgenie-frontend:latest" "jobgenie-backend:latest" "jobgenie-agent:latest")
    
    for image in "${images[@]}"; do
        if docker images -q "$image" 2>/dev/null | grep -q .; then
            if docker rmi "$image" 2>/dev/null; then
                echo -e "  ${GREEN}✅ Removed image: $image${NC}"
            else
                echo -e "  ${YELLOW}⚠️  Could not remove image: $image (may be in use)${NC}"
            fi
        else
            echo -e "  ${BLUE}ℹ️  Image not found: $image${NC}"
        fi
    done
    
    # Remove dangling images
    if docker image prune -f >/dev/null 2>&1; then
        echo -e "  ${GREEN}✅ Cleaned up dangling images${NC}"
    fi
fi

# Remove network if requested
if [ "$REMOVE_NETWORK" = true ]; then
    echo -e "${BLUE}🗑️  Removing Docker network...${NC}"
    
    if docker network ls -q --filter name=jobgenie-network | grep -q .; then
        if docker network rm jobgenie-network 2>/dev/null; then
            echo -e "  ${GREEN}✅ Removed network: jobgenie-network${NC}"
        else
            echo -e "  ${YELLOW}⚠️  Could not remove network (may be in use)${NC}"
        fi
    else
        echo -e "  ${BLUE}ℹ️  Network not found: jobgenie-network${NC}"
    fi
fi

# Clean up temporary files
echo -e "${BLUE}🧹 Cleaning up temporary files...${NC}"

temp_dirs=("./backend/uploads" "./backend/logs" "./agent/logs" "./agent/temp" "./frontend/logs")

for dir in "${temp_dirs[@]}"; do
    if [ -d "$dir" ]; then
        if rm -rf "$dir"/* 2>/dev/null; then
            echo -e "  ${GREEN}✅ Cleaned: $dir${NC}"
        else
            echo -e "  ${BLUE}ℹ️  Nothing to clean in: $dir${NC}"
        fi
    fi
done

# Show remaining containers and volumes
echo -e "\n${BLUE}📋 Remaining Docker Resources:${NC}"

# Show remaining JobGenie containers
jobgenie_containers=$(docker ps -a --format "table {{.Names}}\t{{.Status}}" | grep jobgenie || true)
if [ -n "$jobgenie_containers" ]; then
    echo -e "\n${YELLOW}Containers:${NC}"
    echo "$jobgenie_containers"
else
    echo -e "${GREEN}✅ No JobGenie containers remaining${NC}"
fi

# Show remaining JobGenie volumes
jobgenie_volumes=$(docker volume ls --format "table {{.Name}}" | grep jobgenie || true)
if [ -n "$jobgenie_volumes" ]; then
    echo -e "\n${YELLOW}Volumes:${NC}"
    echo "$jobgenie_volumes"
else
    echo -e "${GREEN}✅ No JobGenie volumes remaining${NC}"
fi

# Show remaining JobGenie images
jobgenie_images=$(docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}" | grep jobgenie || true)
if [ -n "$jobgenie_images" ]; then
    echo -e "\n${YELLOW}Images:${NC}"
    echo "$jobgenie_images"
else
    echo -e "${GREEN}✅ No JobGenie images remaining${NC}"
fi

# Final status
echo -e "\n${GREEN}🎉 JobGenie cleanup completed!${NC}"

# Show what was done
echo -e "\n${BLUE}📋 Summary:${NC}"
echo -e "  ${GREEN}✅ Stopped all containers${NC}"

if [ "$REMOVE_VOLUMES" = true ]; then
    echo -e "  ${GREEN}✅ Removed persistent volumes${NC}"
fi

if [ "$REMOVE_IMAGES" = true ]; then
    echo -e "  ${GREEN}✅ Removed built images${NC}"
fi

if [ "$REMOVE_NETWORK" = true ]; then
    echo -e "  ${GREEN}✅ Removed Docker network${NC}"
fi

echo -e "  ${GREEN}✅ Cleaned temporary files${NC}"

# Show restart instructions
echo -e "\n${BLUE}🔄 To restart JobGenie:${NC}"
echo "  ./start-jobgenie.sh"

if [ "$REMOVE_VOLUMES" = true ]; then
    echo -e "\n${YELLOW}⚠️  Note: Database will need to be reinitialized${NC}"
fi 