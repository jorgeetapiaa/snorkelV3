# Pinned slim Node base (still needed for React UI build).
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

# Install system packages for C++ build and tooling.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        g++ \
        make \
        libasio-dev \
        libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/*

# Download Crow v1.3.1 header-only HTTP framework.
RUN curl -sSL https://github.com/CrowCpp/Crow/archive/refs/tags/v1.3.1.tar.gz \
    | tar xz -C /tmp \
    && cp -r /tmp/Crow-1.3.1/include/* /usr/local/include/ \
    && rm -rf /tmp/Crow-1.3.1

# Download nlohmann/json v3.12.0 single header.
RUN mkdir -p /usr/local/include/nlohmann \
    && curl -sSL -o /usr/local/include/nlohmann/json.hpp \
       https://github.com/nlohmann/json/releases/download/v3.12.0/json.hpp

# Download cpp-httplib v0.39.0 single header (used by demo client).
RUN curl -sSL -o /usr/local/include/httplib.h \
    https://raw.githubusercontent.com/yhirose/cpp-httplib/v0.39.0/httplib.h

# Copy starter app for agent to edit.
COPY starter/ /app/

# Install pinned npm dependencies for React UI.
RUN npm --prefix /app/ui ci \
    && npm cache clean --force
