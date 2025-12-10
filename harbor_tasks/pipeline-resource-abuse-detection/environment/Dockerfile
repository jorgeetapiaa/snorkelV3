# Hint from Snorkel
# Base Dockerfile or image that fully sets up the environment, including all required tools, resources, and dependencies.
# It should be reproducible, lightweight, and run without privileged mode.

FROM python:3.13-slim-bookworm

WORKDIR /app

COPY data /app/data
COPY requirements.txt /app/requirements.txt
RUN mkdir -p /app/src /app/output \
    && pip install --no-cache-dir -r /app/requirements.txt
