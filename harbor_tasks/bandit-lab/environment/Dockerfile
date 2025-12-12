FROM python:3.13-slim-bookworm

WORKDIR /app

RUN pip install --no-cache-dir numpy==2.2.1 scipy==1.15.0

RUN mkdir -p /app/bandit_framework
RUN mkdir -p /app/data
RUN mkdir -p /app/outputs

COPY scenario_config.json /app/data/scenario_config.json
COPY arm_hierarchy.json /app/data/arm_hierarchy.json
COPY context_stream.jsonl /app/data/context_stream.jsonl
