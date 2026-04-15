FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

RUN apt-get update && apt-get install -y python3=3.11.2-1+b1 build-essential=12.9 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY starter/package.json /app/package.json
COPY starter/package-lock.json /app/package-lock.json
RUN cd /app && npm ci --omit=dev
COPY starter/game-tui.js /app/game-tui.js
COPY starter/api-reference.md /app/api-reference.md
COPY starter/db-schema.sql /app/db-schema.sql
COPY starter/engine-contract.md /app/engine-contract.md
COPY starter/cli-reference.md /app/cli-reference.md
COPY starter/lib /app/lib
