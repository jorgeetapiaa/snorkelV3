FROM python:3.13.2-slim-bookworm

WORKDIR /app

# Copy mocked API server (environment-owned, not test-owned)
COPY app/api_server.py /app/api_server.py

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
        golang-go=2:1.19~1 \
    && rm -rf /var/lib/apt/lists/*

# Pre-initialize Go module with SQLite dependency for solution
RUN go mod init app && go get modernc.org/sqlite@v1.29.0
