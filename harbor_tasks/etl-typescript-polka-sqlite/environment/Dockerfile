FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

COPY app/api_server.js /app/api_server.js
COPY app/api_response_schema.json /app/api_response_schema.json
COPY app/db_schema.sql /app/db_schema.sql
COPY app/csv_schema.txt /app/csv_schema.txt

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        make \
        g++ \
    && rm -rf /var/lib/apt/lists/*

RUN npm init -y \
    && npm install better-sqlite3@11.8.1 \
    && npm install -g tsx@4.19.0
