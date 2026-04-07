# Pinned slim Python base for the Flask server.
FROM python:3.11-slim@sha256:ad65166ad2583036804a3f772ec8f1cad733cf77d631c6840ab1ea9231b6b350

WORKDIR /app

# Install system packages and Node.js 20 (needed for React UI build and demo player).
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        gnupg \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
       | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_20.x nodistro main" \
       > /etc/apt/sources.list.d/nodesource.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

# Copy starter app for agent to edit.
COPY starter/ /app/

# Install pinned Python dependencies.
RUN pip install --no-cache-dir -r requirements.txt

# Install pinned Node dependencies for UI and demo from lockfiles.
RUN npm ci \
    && npm --prefix /app/ui ci \
    && npm cache clean --force
