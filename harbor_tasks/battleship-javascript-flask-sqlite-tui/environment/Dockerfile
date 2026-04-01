# Use Terminal-Bench Ubuntu base; do not copy tests/ or solution/ into the image.
FROM python:3.11-slim

# Install Node.js 20 LTS (pinned major; task solver installs project dependencies).
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN pip install --no-cache-dir flask==3.0.0
