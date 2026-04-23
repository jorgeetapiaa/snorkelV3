FROM golang:1.21-bookworm
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# Copies only environment/task_file/ — tests/ and solution/ are NOT included
COPY task_file/ /app/task_file/
RUN mkdir -p /app/task_file/output_data
