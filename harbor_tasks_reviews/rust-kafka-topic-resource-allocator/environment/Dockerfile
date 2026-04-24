FROM rust:1.82-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip bash curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY task_file /app/task_file
RUN mkdir -p /app/task_file/output_data && \
    python3 /app/task_file/scripts/generate_data.py /app/task_file/input_data
