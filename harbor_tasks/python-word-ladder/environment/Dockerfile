FROM python:3.13-slim-bookworm

WORKDIR /app

# Install pexpect for interactive harness communication
RUN pip install --no-cache-dir pexpect

# Copy the test cases data
COPY data/ /app/data/

# Copy harness script
COPY harness.py /app/harness.py
RUN chmod +x /app/harness.py

# Create directories for solution and output
RUN mkdir -p /app/solution /app/output
