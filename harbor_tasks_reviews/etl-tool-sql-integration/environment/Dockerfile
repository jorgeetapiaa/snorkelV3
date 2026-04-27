FROM debian:bookworm-20260421-slim@sha256:5a2a80d11944804c01b8619bc967e31801ec39bf3257ab80b91070eb23625644

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends sqlite3 bash ca-certificates && rm -rf /var/lib/apt/lists/*
COPY app/ /app/
RUN mkdir -p /app/data \
    && sqlite3 /app/data/source.db "CREATE TABLE sales (customer_name TEXT NOT NULL, amount REAL NOT NULL); INSERT INTO sales VALUES ('Alice',150),('Bob',50),('Alice',200);" \
    && sqlite3 /app/data/target.db "VACUUM;"
