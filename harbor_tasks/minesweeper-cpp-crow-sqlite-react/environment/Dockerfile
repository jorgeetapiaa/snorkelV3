# Pinned slim Node base so the task can build the React UI and native C++ binaries.
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

# Install the native toolchain, SQLite and curl development headers, Python for UI serving,
# and git so Crow can be fetched at a pinned commit during the image build.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates=20230311+deb12u1 \
        curl=7.88.1-10+deb12u14 \
        g++=4:12.2.0-3 \
        git=1:2.39.5-0+deb12u3 \
        libasio-dev=1:1.22.1-1 \
        libcurl4-openssl-dev=7.88.1-10+deb12u14 \
        libsqlite3-dev=3.40.1-2+deb12u2 \
        make=4.3-4.1 \
        python3=3.11.2-1+b1 \
    && rm -rf /var/lib/apt/lists/*

# Install Crow headers from a pinned upstream revision.
RUN git clone --depth 1 --branch v1.2.1.2 https://github.com/CrowCpp/Crow.git /tmp/crow \
    && cd /tmp/crow \
    && git checkout 2f224d4622381ef02d47fc03d1fcbe0190f079d5 \
    && cp -r include/* /usr/local/include/ \
    && rm -rf /tmp/crow

# Copy starter app for agent to edit.
COPY starter/ /app/

# Install pinned frontend dependencies from the UI lockfile.
RUN npm --prefix /app/ui ci \
    && npm cache clean --force
