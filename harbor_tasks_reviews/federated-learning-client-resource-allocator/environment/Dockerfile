FROM python:3.11.12-slim-bookworm@sha256:dbf1de478a55d6763afaa39c2f3d7b54b25230614980276de5cacdde79529d0c

WORKDIR /app

COPY task_file /app/task_file

RUN rm -f /app/task_file/output_data/client_allocations.jsonl \
          /app/task_file/output_data/allocation_summary.json && \
    mkdir -p /app/task_file/output_data

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl build-essential pkg-config ca-certificates && \
    rm -rf /var/lib/apt/lists/* && \
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
        sh -s -- -y --default-toolchain 1.79.0 --profile minimal && \
    . "$HOME/.cargo/env" && \
    mkdir -p /tmp/precache/src && \
    echo 'fn main(){}' > /tmp/precache/src/main.rs && \
    printf '[package]\nname="precache"\nversion="0.1.0"\nedition="2021"\n[dependencies]\nserde = { version = "=1.0.228", features = ["derive"] }\nserde_json = "=1.0.149"\n' \
        > /tmp/precache/Cargo.toml && \
    cd /tmp/precache && cargo build --release 2>/dev/null || true && \
    rm -rf /tmp/precache

ENV PATH="/root/.cargo/bin:${PATH}"
