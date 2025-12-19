FROM python:3.13-slim-bookworm

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install numpy
RUN pip install --no-cache-dir \
    numpy==2.1.1

# Copy opponent program
COPY opponent.py /app/opponent.py
RUN chmod +x /app/opponent.py

# Create application directory
RUN mkdir -p /app/output

WORKDIR /app

