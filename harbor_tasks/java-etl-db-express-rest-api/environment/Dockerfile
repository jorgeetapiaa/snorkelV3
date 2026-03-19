FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy Express API server (Node.js)
COPY app/api_server.js /app/api_server.js

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        default-jdk-headless \
        libgoogle-gson-java \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get update \
    && apt-get install -y nodejs \
    && npm init -y \
    && npm install express@4.21.0 \
    && curl -fsSL -o /usr/share/java/sqlite-jdbc.jar \
        "https://repo1.maven.org/maven2/org/xerial/sqlite-jdbc/3.44.1.0/sqlite-jdbc-3.44.1.0.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-api.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-api/2.0.9/slf4j-api-2.0.9.jar" \
    && curl -fsSL -o /usr/share/java/slf4j-nop.jar \
        "https://repo1.maven.org/maven2/org/slf4j/slf4j-nop/2.0.9/slf4j-nop-2.0.9.jar" \
    && rm -rf /var/lib/apt/lists/*
