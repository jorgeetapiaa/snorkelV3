FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy mocked API server (environment-owned, not test-owned)
COPY app/api_server.py /app/api_server.py

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        python3 \
        make \
        g++ \
        sqlite3 \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get update \
    && apt-get install -y nodejs \
    && npm init -y \
    && npm install better-sqlite3@11.8.1 \
    && npm install -g tsx@4.19.0 \
    && rm -rf /var/lib/apt/lists/*
