FROM python:3.13-slim-bookworm

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        default-jdk-headless \
        libgoogle-gson-java \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copy mocked API server (environment-owned, not test-owned)
# Build context is environment/ dir, so path is relative to that
COPY app/api_server.py /app/api_server.py
