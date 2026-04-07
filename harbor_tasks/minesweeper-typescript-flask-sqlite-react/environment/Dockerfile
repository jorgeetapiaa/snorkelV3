# Pinned slim Python base for the Flask server.
FROM python:3.11-slim@sha256:ad65166ad2583036804a3f772ec8f1cad733cf77d631c6840ab1ea9231b6b350

WORKDIR /app

# Install system packages needed for native Node builds and tooling.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js 20 from the official binary tarball (avoids NodeSource apt
# repo which pulls in Debian's python3.13 and shadows the base image Python).
# Use .tar.gz so tar does not need xz-utils (not present in slim images).
RUN curl -fsSL https://nodejs.org/dist/v20.18.3/node-v20.18.3-linux-x64.tar.gz \
    | tar -xzf - --strip-components=1 -C /usr/local

# Copy starter app for agent to edit.
COPY starter/ /app/

# Install pinned Python dependencies.
RUN pip install --no-cache-dir -r requirements.txt

# Install pinned Node dependencies for UI and demo from lockfiles.
RUN npm ci \
    && npm --prefix /app/ui ci \
    && npm cache clean --force
