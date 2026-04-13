FROM debian:bookworm-slim

RUN apt-get update -qq && apt-get install -y -qq sqlite3 python3 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY task_file/data /app/data
RUN mkdir -p /app/output

# Verify DB integrity on build
RUN sqlite3 /app/data/library.db "SELECT COUNT(*) FROM books;" > /dev/null
