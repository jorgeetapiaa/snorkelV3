FROM python:3.13-slim-bookworm

WORKDIR /app

COPY app/ /app/app/
COPY data/colony_config.json /app/colony_config.json
# Trusted copy for verifier to prevent agent tampering
RUN mkdir -p /trusted
COPY data/colony_config.json /trusted/colony_config.json
COPY app/colony_sim.py /trusted/colony_sim.py
# Make trusted directory read-only
RUN chmod -R 555 /trusted

RUN mkdir -p /app/output
