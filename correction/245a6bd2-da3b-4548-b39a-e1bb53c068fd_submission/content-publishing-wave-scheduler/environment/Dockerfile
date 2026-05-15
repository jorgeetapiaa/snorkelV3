FROM python:3.11-slim

WORKDIR /app

# Copy task files (NOT tests or solution - those are mounted by harness)
COPY task_file/ /app/task_file/

# Create output directory
RUN mkdir -p /app/task_file/output_data

# Set working directory for task execution
WORKDIR /app/task_file
