FROM python:3.13-slim

WORKDIR /app

# Install system dependencies (none required for this task)
RUN apt-get update && rm -rf /var/lib/apt/lists/*

# Create packets directory
RUN mkdir -p /app/packets

# Copy and run Python script to generate test packet files
COPY generate_packets.py /tmp/generate_packets.py
RUN python3 /tmp/generate_packets.py && rm -f /tmp/generate_packets.py

# Note: Do NOT copy tests/ or solution/ directories
# Tests are copied by the harness after the agent runs
# Solution is not needed in the environment


