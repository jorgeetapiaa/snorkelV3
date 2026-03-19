FROM python:3.13.2-slim-bookworm

WORKDIR /app

# Copy Express API server (Node.js)
COPY app/api_server.js /app/api_server.js

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
        default-jdk-headless=2:1.17-74 \
        libgoogle-gson-java=2.10-1 \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get update \
    && apt-get install -y --no-install-recommends nodejs=20.18.3-1nodesource1 \
    && npm init -y \
    && npm install express@4.21.0 \
    && curl -fsSL -o /usr/share/java/sqlite-jdbc.jar \
        "https://repo1.maven.org/maven2/org/xerial/sqlite-jdbc/3.44.1.0/sqlite-jdbc-3.44.1.0.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-api.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-api/2.0.9/slf4j-api-2.0.9.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-nop.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-nop/2.0.9/slf4j-nop-2.0.9.jar" \
    && rm -rf /var/lib/apt/lists/*
