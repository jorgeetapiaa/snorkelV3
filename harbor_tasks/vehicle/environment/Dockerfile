FROM python:3.13-slim-bookworm

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy order instructions program
COPY order_instructions.py /app/order_instructions.py
RUN chmod +x /app/order_instructions.py

# Create application directory
RUN mkdir -p /app/output

WORKDIR /app

