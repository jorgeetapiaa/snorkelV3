FROM python:3.11-slim-bookworm
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create required directories
RUN mkdir -p /app/output /logs/verifier /logs/agent

# Copy data files only (agent must create validator.py)
COPY data/ /app/data/

# Python standard library hashlib is sufficient - no pip installs needed

# Set environment variables
ENV PYTHONIOENCODING=utf-8
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

# Tests/solution mounted at runtime; do not COPY them

