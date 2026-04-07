FROM node:20.18.3-bookworm-slim@sha256:ffc11dbf16dd0abcbb7b837410601b4d5592db2d03741e13a4a5336ab74d7ccb AS node-source
FROM python:3.13.2-slim-bookworm@sha256:6b3223eb4d93718828223966ad316909c39813dee3ee9395204940500792b740

WORKDIR /app

# Copy Node.js binaries and npm from the first stage
COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
COPY app/api_server.py /app/api_server.py

RUN mkdir -p /app/data/logs

# Install system dependencies with version pins for reproducibility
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