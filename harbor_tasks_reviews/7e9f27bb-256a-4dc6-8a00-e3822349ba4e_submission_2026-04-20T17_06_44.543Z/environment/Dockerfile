FROM golang:1.21-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-openbsd \
    procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY task_file/ /app/

RUN mkdir -p /app/bin /app/data /app/logs

RUN cd /app && go build -ldflags="-s -w" -o bin/kvstore-server ./cmd/server \
    && go build -ldflags="-s -w" -o bin/kvstore-cli ./cmd/cli

RUN chmod +x /app/scripts/*.sh
