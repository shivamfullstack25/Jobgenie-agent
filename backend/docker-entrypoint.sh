#!/bin/bash
set -e

# JobGenie Backend Docker Entrypoint Script
# Handles database migrations, health checks, and startup

echo "🚀 Starting JobGenie Backend..."

# Function to wait for database
wait_for_db() {
    echo "⏳ Waiting for PostgreSQL to be ready..."
    
    while ! python -c "
import psycopg
import os
import time
import sys

try:
    conn = psycopg.connect(
        host=os.getenv('DATABASE_HOST', 'postgres'),
        port=os.getenv('DATABASE_PORT', '5432'),
        user=os.getenv('POSTGRES_USER', 'jobgenie_user'),
        password=os.getenv('POSTGRES_PASSWORD', 'securepassword'),
        dbname=os.getenv('POSTGRES_DB', 'jobgenie_db')
    )
    conn.close()
    print('✅ Database connection successful')
except Exception as e:
    print(f'❌ Database connection failed: {e}')
    sys.exit(1)
"; do
        echo "⏳ Waiting for database... (retrying in 2 seconds)"
        sleep 2
    done
    
    echo "✅ PostgreSQL is ready!"
}

# Function to wait for Redis
wait_for_redis() {
    echo "⏳ Waiting for Redis to be ready..."
    
    while ! python -c "
import redis
import os
import sys

try:
    redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
    r = redis.from_url(redis_url)
    r.ping()
    print('✅ Redis connection successful')
except Exception as e:
    print(f'❌ Redis connection failed: {e}')
    sys.exit(1)
"; do
        echo "⏳ Waiting for Redis... (retrying in 2 seconds)"
        sleep 2
    done
    
    echo "✅ Redis is ready!"
}

# Function to run database migrations
run_migrations() {
    echo "🔄 Running database migrations..."
    
    if alembic upgrade head; then
        echo "✅ Database migrations completed successfully"
    else
        echo "❌ Database migrations failed"
        exit 1
    fi
}

# Function to create initial data
create_initial_data() {
    echo "📊 Creating initial data..."
    
    python -c "
import asyncio
from app.core.database import create_db_and_tables

async def main():
    try:
        await create_db_and_tables()
        print('✅ Initial database setup completed')
    except Exception as e:
        print(f'❌ Initial database setup failed: {e}')

asyncio.run(main())
"
}

# Function to validate environment
validate_environment() {
    echo "🔍 Validating environment variables..."
    
    required_vars=(
        "POSTGRES_USER"
        "POSTGRES_PASSWORD" 
        "POSTGRES_DB"
        "DATABASE_HOST"
        "REDIS_URL"
    )
    
    missing_vars=()
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -ne 0 ]; then
        echo "❌ Missing required environment variables:"
        printf '  - %s\n' "${missing_vars[@]}"
        exit 1
    fi
    
    echo "✅ Environment validation passed"
}

# Function to show configuration
show_configuration() {
    echo "📋 JobGenie Configuration:"
    echo "  Database Host: ${DATABASE_HOST:-postgres}"
    echo "  Database Port: ${DATABASE_PORT:-5432}"
    echo "  Database Name: ${POSTGRES_DB:-jobgenie_db}"
    echo "  Database User: ${POSTGRES_USER:-jobgenie_user}"
    echo "  Redis URL: ${REDIS_URL:-redis://redis:6379/0}"
    echo "  OpenAI API: ${OPENAI_API_KEY:+[SET]}${OPENAI_API_KEY:-[NOT SET]}"
    echo "  Environment: ${ENV:-development}"
    echo "  Debug Mode: ${DEBUG:-false}"
}

# Main execution
main() {
    echo "🎯 JobGenie Backend Initialization"
    echo "=================================="
    
    # Validate environment
    validate_environment
    
    # Show configuration
    show_configuration
    
    # Wait for dependencies
    wait_for_db
    wait_for_redis
    
    # Run migrations only if SKIP_MIGRATIONS is not set
    if [ "${SKIP_MIGRATIONS}" != "true" ]; then
        run_migrations
        create_initial_data
    else
        echo "⏭️  Skipping migrations (SKIP_MIGRATIONS=true)"
    fi
    
    echo "🎉 Initialization completed successfully!"
    echo "🚀 Starting FastAPI application..."
    echo "=================================="
    
    # Execute the command passed to the script
    exec "$@"
}

# Handle script arguments
case "$1" in
    "bash"|"sh"|"/bin/bash"|"/bin/sh")
        # If running shell, skip initialization
        exec "$@"
        ;;
    "alembic")
        # If running alembic commands, wait for DB but skip migrations
        wait_for_db
        exec "$@"
        ;;
    "python")
        # If running Python scripts, wait for dependencies
        wait_for_db
        wait_for_redis
        exec "$@"
        ;;
    *)
        # Default: run full initialization
        main "$@"
        ;;
esac 