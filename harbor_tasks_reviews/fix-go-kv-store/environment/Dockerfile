FROM golang:1.21-bookworm@sha256:c6a5b9308b3f3095e8fde83c8bf4d68bd101fce606c1a0a1394522542509dda9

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
