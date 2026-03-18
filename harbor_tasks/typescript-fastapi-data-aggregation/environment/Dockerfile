FROM python:3.13-slim-bookworm

WORKDIR /app

# API server is in tests/ (mounted by harness at verification time only).
# Not copied into image so agent cannot inspect data during run.

RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs npm \
    && npm install -g tsx@4.19.0 \
    && rm -rf /var/lib/apt/lists/*
