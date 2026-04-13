FROM rust:1.87.0-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY app/ /app/

# Pre-compile so the agent doesn't wait for a fresh build
RUN cargo build --release 2>&1 && \
    cp /app/target/release/crc-verifier /app/crc-verifier && \
    chmod +x /app/crc-verifier
