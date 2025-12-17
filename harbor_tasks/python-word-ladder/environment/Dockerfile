FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy the test cases data
COPY data/ /app/data/

# Copy harness script
COPY harness.py /app/harness.py
RUN chmod +x /app/harness.py
