FROM node:20.18.3-bookworm-slim AS node-source
FROM python:3.13.2-slim-bookworm

WORKDIR /app

# Copy Node.js binaries and npm from the first stage
COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
COPY app/api_server.py /app/api_server.py

# Logs directory (tests copy log_data.ndjson here at runtime)
RUN mkdir -p /app/data/logs

# Install Flask for API server (started by verifier during tests)
RUN pip install --no-cache-dir flask==3.0.0

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
        make=4.3-4.1 \
        g++=4:12.2.0-3 \
    && rm -rf /var/lib/apt/lists/*

# Initialize and install Node dependencies
RUN npm init -y \
    && npm install better-sqlite3@11.8.1 \
    && npm install -g tsx@4.19.0