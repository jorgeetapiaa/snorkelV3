FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb AS node-source
FROM python:3.13.2-slim-bookworm@sha256:0b3498e251759df85a00474be7d3b791d6abe1600ce3531a649e42964749655f

WORKDIR /app

# Copy Node.js binaries and npm from the first stage
COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
COPY app/api_server.py /app/api_server.py
COPY app/api_response_schema.json /app/api_response_schema.json
COPY app/db_schema.sql /app/db_schema.sql
COPY app/csv_schema.txt /app/csv_schema.txt

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        make \
        g++ \
    && rm -rf /var/lib/apt/lists/*

# Initialize and install Node dependencies
RUN npm init -y \
    && npm install better-sqlite3@11.8.1 \
    && npm install -g tsx@4.19.0