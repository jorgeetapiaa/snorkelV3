FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

# tmux and asciinema are required for the harness to start an agent session.
# python3 plus the pinned packages below run the offline verifier (tests/test.sh).
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asciinema \
        ca-certificates \
        python3 \
        python3-venv \
        tmux \
    && rm -rf /var/lib/apt/lists/*

# Bake verifier dependencies into the image so tests/test.sh runs with no network.
RUN python3 -m venv /opt/verifier-venv
COPY requirements.lock /tmp/requirements.lock
RUN /opt/verifier-venv/bin/pip install --no-cache-dir --require-hashes --no-deps -r /tmp/requirements.lock \
    && rm /tmp/requirements.lock
ENV PATH="/opt/verifier-venv/bin:${PATH}"

RUN mkdir -p /app/runtime /app/src

# Project manifest first, then source and supporting assets (least to most volatile).
COPY package.json /app/package.json
COPY src /app/src
COPY docs /app/docs
COPY schemas /app/schemas
COPY examples /app/examples

EXPOSE 8814
CMD ["sleep", "infinity"]
