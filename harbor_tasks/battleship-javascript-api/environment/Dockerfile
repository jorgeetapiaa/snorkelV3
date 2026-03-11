FROM python:3.13-slim-bookworm

# Runtime requirements:
# - Python + Flask for provided Battleship API server
# - Node.js 20 for agent-side JavaScript + Ink client
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    pip install --no-cache-dir flask==3.0.3 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY environment/api_server.py /app/api_server.py
