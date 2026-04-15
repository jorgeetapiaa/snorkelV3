FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb AS node-source
FROM python:3.13.2-slim-bookworm@sha256:0b3498e251759df85a00474be7d3b791d6abe1600ce3531a649e42964749655f

WORKDIR /app

# Copy Node.js binaries and npm from the first stage
COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Copy clues API (environment-owned, not test-owned)
COPY app/clues_api.py /app/clues_api.py
COPY app/board_schema.json /app/board_schema.json
COPY app/solver_output_schema.json /app/solver_output_schema.json
COPY app/ui-contract.md /app/ui-contract.md
COPY app/solver-contract.md /app/solver-contract.md

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Flask for clues API (pinned)
RUN pip install --no-cache-dir Flask==3.0.0
