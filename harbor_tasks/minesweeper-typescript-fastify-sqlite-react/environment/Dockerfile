# Pinned slim Node base for this TypeScript/React task.
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

# Install only the system packages needed for native Node builds and tooling.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        python3 \
        make \
        g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy starter app for agent to edit.
COPY starter/ /app/

# Copy reference contracts and schemas.
COPY app/api_contract.md /app/api_contract.md
COPY app/engine_contract.md /app/engine_contract.md
COPY app/ui_contract.md /app/ui_contract.md
COPY app/demo_result_schema.json /app/demo_result_schema.json

# Install pinned application dependencies from lockfiles.
RUN npm ci \
    && npm --prefix /app/ui ci \
    && npm cache clean --force
