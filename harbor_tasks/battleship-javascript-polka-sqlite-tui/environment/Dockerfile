FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

RUN apt-get update && apt-get install -y python3=3.11.2-1+b1 build-essential=12.9 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY starter/ /app/
RUN cd /app && npm install --omit=dev
