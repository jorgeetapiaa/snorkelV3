FROM node:20.18.3-bookworm-slim AS node-source
FROM python:3.13.2-slim-bookworm

WORKDIR /app

# Copy Node.js binaries and npm from the first stage
COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Copy clues API (environment-owned, not test-owned)
COPY app/clues_api.py /app/clues_api.py

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
    && rm -rf /var/lib/apt/lists/*

# Install Flask for clues API (pinned)
RUN pip install --no-cache-dir Flask==3.0.0
