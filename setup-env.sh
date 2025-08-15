#!/bin/bash

# JobGenie Environment Setup Script
# =================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "🔧 Setting up JobGenie Environment"
echo "=================================="

# Check if .env already exists
if [ -f .env ]; then
    echo -e "${YELLOW}⚠️  .env file already exists. Backing up as .env.backup${NC}"
    cp .env .env.backup
fi

# Create main .env file
echo "Creating main .env file..."
cat > .env << 'EOF'
# JobGenie Environment Configuration
# =================================

# Database Configuration
POSTGRES_USER=jobgenie_user
POSTGRES_PASSWORD=securepassword123
POSTGRES_DB=jobgenie_db
POSTGRES_PORT=5432

# Cache & Message Broker
REDIS_PORT=6379

# Service Ports
BACKEND_PORT=8000
AGENT_PORT=9000
FRONTEND_PORT=3000

# Security (CHANGE IN PRODUCTION!)
SECRET_KEY=your-super-secret-jwt-key-change-in-production-environment

# AI Configuration (REQUIRED - UPDATE THIS!)
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4
ANTHROPIC_API_KEY=
MISTRAL_API_KEY=

# Application Settings
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
VERSION=1.0.0

# Admin Tools
PGADMIN_EMAIL=admin@jobgenie.local
PGADMIN_PASSWORD=admin123
PGADMIN_PORT=5050

# Feature Flags
ENABLE_AUTO_APPLY=true
ENABLE_ANALYTICS=true
ENABLE_REALTIME_NOTIFICATIONS=true

# AI Service Settings
LANGCHAIN_VERBOSE=false
CREWAI_VERBOSE=true
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_TIMEOUT=30000

# File Upload
MAX_FILE_SIZE=10485760
EOF

echo -e "${GREEN}✅ Created .env file${NC}"

# Prompt for OpenAI API key
echo ""
echo -e "${YELLOW}🔑 IMPORTANT: You need to set your OpenAI API key!${NC}"
read -p "Enter your OpenAI API key (or press Enter to skip): " api_key

if [ -n "$api_key" ]; then
    # Update the API key in .env
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/OPENAI_API_KEY=.*/OPENAI_API_KEY=$api_key/" .env
    else
        # Linux
        sed -i "s/OPENAI_API_KEY=.*/OPENAI_API_KEY=$api_key/" .env
    fi
    echo -e "${GREEN}✅ OpenAI API key updated${NC}"
else
    echo -e "${YELLOW}⚠️  Skipped API key setup. Update OPENAI_API_KEY in .env manually.${NC}"
fi

# Security prompt
echo ""
echo -e "${YELLOW}🔒 Security Notice:${NC}"
echo "For production deployment, make sure to:"
echo "  1. Change SECRET_KEY to a secure random string"
echo "  2. Change POSTGRES_PASSWORD to a strong password"
echo "  3. Set DEBUG=false"
echo "  4. Use HTTPS in production"

echo ""
echo -e "${GREEN}🎉 Environment setup complete!${NC}"
echo ""
echo "Next steps:"
echo "  1. Review and update .env file as needed"
echo "  2. Run: ./deploy-jobgenie.sh deploy"
echo "  3. Access at: http://localhost:3000" 