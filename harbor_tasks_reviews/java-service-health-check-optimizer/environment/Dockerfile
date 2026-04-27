FROM eclipse-temurin:17-jdk-jammy@sha256:978ed38b7785312f7761bee5e24cfcd7ac2fe466c5f07acee7b322e0bae6d0ec

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 python3-pip bash curl tmux && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY task_file /app/task_file

RUN mkdir -p /app/task_file/output_data && \
    python3 /app/task_file/scripts/generate_data.py /app/task_file/input_data

RUN echo "=== Build complete ===" && \
    python3 --version && \
    java -version && \
    wc -l /app/task_file/input_data/services.jsonl && \
    ls -lh /app/task_file/input_data/
