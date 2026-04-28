FROM node:20-bookworm-slim@sha256:677c9bc72e8f52777aa42241fdb12a0aa87dc23f76299871686443907619f767

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash=5.2.15-2+b10 \
    ca-certificates=20230311+deb12u1 \
    coreutils=9.1-1 \
    curl=7.88.1-10+deb12u14 \
    jq=1.6-2.1+deb12u1 \
    python3=3.11.2-1+b1 \
    && rm -rf /var/lib/apt/lists/*

COPY src /app/environment/src
COPY fixtures /app/environment/fixtures
COPY tools /app/tools
COPY package.json /app/package.json

RUN mkdir -p /app/output
