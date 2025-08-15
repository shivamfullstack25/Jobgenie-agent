# JobGenie Agent Microservice Dockerfile
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV STORAGE_PATH="/app/storage"

# Install system dependencies required for Playwright
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    gnupg \
    ca-certificates \
    libnss3 \
    libnspr4 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libgtk-3-0 \
    libgbm1 \
    libasound2 \
    libatspi2.0-0 \
    libxrandr2 \
    libxcomposite1 \
    libxdamage1 \
    libxss1 \
    libxtst6 \
    libx11-xcb1 \
    libxcursor1 \
    libxi6 \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user
RUN useradd --create-home --shell /bin/bash agent && \
    mkdir -p /app/storage/logs /app/storage/uploads /app/storage/temp && \
    chown -R agent:agent /app

# Set work directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Switch to non-root user
USER agent

# Install Playwright browsers for the agent user
RUN playwright install chromium && \
    playwright install-deps chromium || true

# Copy application code
COPY --chown=agent:agent app/ ./app/

# Create necessary directories
RUN mkdir -p /app/storage/logs /app/storage/uploads /app/storage/temp /app/.cache/playwright

# Expose port
EXPOSE 9000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:9000/health || exit 1

# Set default environment variables
ENV AGENT_HOST=0.0.0.0
ENV AGENT_PORT=9000
ENV LOG_LEVEL=INFO
ENV PLAYWRIGHT_HEADLESS=true

# Start the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9000", "--workers", "1"] 