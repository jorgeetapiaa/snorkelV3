FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.lock /tmp/requirements.lock
RUN python3 -m venv /opt/power-dispatch-verifier \
  && /opt/power-dispatch-verifier/bin/pip install --no-cache-dir --require-hashes --no-deps -r /tmp/requirements.lock \
  && rm /tmp/requirements.lock

ENV PATH="/opt/power-dispatch-verifier/bin:${PATH}"

RUN mkdir -p /app/runtime /opt/power-dispatch
COPY package.json /opt/power-dispatch/package.json
COPY src /opt/power-dispatch/src
COPY docs /app/docs
COPY schemas /app/schemas
COPY examples /app/examples

EXPOSE 8802
CMD ["sleep", "infinity"]
