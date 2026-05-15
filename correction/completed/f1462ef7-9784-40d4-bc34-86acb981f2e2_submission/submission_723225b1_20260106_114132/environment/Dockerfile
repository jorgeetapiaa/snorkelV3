FROM python:3.11-slim

WORKDIR /app

# Create directories
RUN mkdir -p /app/data /app/output

# Copy data files
COPY data/warehouses.json /app/data/
COPY data/scenarios_p1.jsonl /app/data/
COPY data/scenarios_p2.jsonl /app/data/
COPY data/scenarios_p3.jsonl /app/data/

# Set permissions
RUN chmod -R 755 /app
