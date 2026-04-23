FROM python:3.11.12-slim-bookworm

WORKDIR /app

# Only the task_file subtree is copied — solution/ and tests/ are never included.
COPY task_file/scripts /app/task_file/scripts
COPY task_file/input_data /app/task_file/input_data

# Generate deterministic input data at build time (seed is fixed in generate_data.py)
RUN python3 /app/task_file/scripts/generate_data.py

RUN mkdir -p /app/task_file/output_data
