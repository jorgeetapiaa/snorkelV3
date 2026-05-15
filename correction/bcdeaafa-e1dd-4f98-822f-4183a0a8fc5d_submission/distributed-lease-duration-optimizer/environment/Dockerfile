FROM ghcr.io/laude-institute/t-bench/python-3-13:20250620

WORKDIR /app

# Copy task files
COPY task_file /app/task_file

# Make sure output directory exists
RUN mkdir -p /app/task_file/output_data

# Set permissions
RUN chmod -R 755 /app

CMD ["/bin/bash"]
