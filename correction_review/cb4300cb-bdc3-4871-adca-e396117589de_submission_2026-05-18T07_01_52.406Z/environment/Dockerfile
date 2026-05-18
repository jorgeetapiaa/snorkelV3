FROM python:3.11-slim-bookworm

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

# Install runtime dependencies (not test deps)
RUN pip install --no-cache-dir \
    pandas==2.2.0 \
    numpy==1.26.4

# Note: Test files and solution are NOT copied here
# They are handled by the harness

