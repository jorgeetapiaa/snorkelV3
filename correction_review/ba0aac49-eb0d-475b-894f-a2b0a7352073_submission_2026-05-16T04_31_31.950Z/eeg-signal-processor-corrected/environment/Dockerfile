FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (PINNED VERSIONS!)
RUN pip install --no-cache-dir \
    numpy==1.26.4 \
    pandas==2.1.4 \
    scipy==1.11.4 \
    pywavelets==1.6.0 \
    matplotlib==3.8.2

# Copy workspace data (NOT solution or tests)
COPY workspace/ /workspace/

# Create logs directories for Harbor
RUN mkdir -p /logs/verifier /logs/agent

# Keep container running
CMD ["sleep", "infinity"]
