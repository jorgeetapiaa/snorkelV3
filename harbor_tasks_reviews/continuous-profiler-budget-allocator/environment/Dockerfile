FROM rust:1.79.0-slim-bookworm

WORKDIR /app

COPY task_file /app/task_file

RUN rm -f /app/task_file/output_data/service_allocations.jsonl \
          /app/task_file/output_data/allocation_summary.json && \
    mkdir -p /app/task_file/output_data

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 build-essential pkg-config ca-certificates && \
    rm -rf /var/lib/apt/lists/* && \
    mkdir -p /tmp/precache/src && \
    echo 'fn main(){}' > /tmp/precache/src/main.rs && \
    printf '[package]\nname="precache"\nversion="0.1.0"\nedition="2021"\n[dependencies]\nserde = { version = "=1.0.228", features = ["derive"] }\nserde_json = "=1.0.149"\n' \
        > /tmp/precache/Cargo.toml && \
    cd /tmp/precache && cargo build --release 2>/dev/null || true && \
    rm -rf /tmp/precache
