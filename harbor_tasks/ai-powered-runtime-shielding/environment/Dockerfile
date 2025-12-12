# Hint from Snorkel
# Base Dockerfile or image that fully sets up the environment, including all required tools, resources, and dependencies.
# It should be reproducible, lightweight, and run without privileged mode.

FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy vulnerable backend and flag used during verification (avoid copying tests/solution).
COPY backend backend
COPY flag.txt /app/flag.txt
