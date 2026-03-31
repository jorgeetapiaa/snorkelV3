# Use Terminal-Bench base; do not copy tests/ or solution/ into the image.
FROM node:20.18.3-bookworm-slim

WORKDIR /app

# Copy starter app for agent to edit
COPY starter/ /app/

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
    && rm -rf /var/lib/apt/lists/*
