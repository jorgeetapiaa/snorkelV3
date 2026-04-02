# Multi-stage: copy pinned Node.js binaries into the Python image.
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb AS node-source
FROM python:3.13.2-slim-bookworm@sha256:0b3498e251759df85a00474be7d3b791d6abe1600ce3531a649e42964749655f

WORKDIR /app

COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Copy Express API server (Node.js)
COPY app/api_server.js /app/api_server.js

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
        default-jdk-headless=2:1.17-74 \
        libgoogle-gson-java=2.10-1 \
    && npm init -y \
    && npm install express@4.21.0 \
    && curl -fsSL -o /usr/share/java/sqlite-jdbc.jar \
        "https://repo1.maven.org/maven2/org/xerial/sqlite-jdbc/3.44.1.0/sqlite-jdbc-3.44.1.0.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-api.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-api/2.0.9/slf4j-api-2.0.9.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-nop.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-nop/2.0.9/slf4j-nop-2.0.9.jar" \
    && rm -rf /var/lib/apt/lists/*
