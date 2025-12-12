FROM python:3.13-slim-bookworm

WORKDIR /app

# Create data directory for object storage
RUN mkdir -p /data && chmod 777 /app /data

# boto3 is pre-installed for the fixture generator
RUN pip install --no-cache-dir boto3==1.35.0