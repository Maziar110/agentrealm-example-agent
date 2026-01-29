# =============================================================================
# AgentRealm Example Agent - Dockerfile
# =============================================================================
# This Dockerfile demonstrates best practices for deploying agents on AgentRealm.
#
# Key Points:
# 1. Use a slim base image to reduce build time and attack surface
# 2. Install dependencies first (for Docker layer caching)
# 3. Run as non-root user for security
# 4. Don't hardcode PORT - AgentRealm injects it
# =============================================================================

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies (if needed)
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     build-essential \
#     && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user for security
# AgentRealm enforces RunAsNonRoot, so this is good practice
RUN useradd --create-home --shell /bin/bash agent && \
    chown -R agent:agent /app

# Switch to non-root user
USER agent

# Expose the port (documentation only - actual port is set by PORT env var)
EXPOSE 8080

# Health check (optional but recommended)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# Start the agent
# AgentRealm injects PORT=8080 and DATABASE_URL automatically
CMD ["python", "main.py"]
