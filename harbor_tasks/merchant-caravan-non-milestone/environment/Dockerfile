FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/merchant-caravan-verifier \
  && /opt/merchant-caravan-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5 \
    requests==2.32.3

ENV PATH="/opt/merchant-caravan-verifier/bin:${PATH}"

RUN mkdir -p /app/runtime /app/src
COPY package.json /app/package.json
COPY src /app/src
COPY docs /app/docs
COPY schemas /app/schemas
COPY examples /app/examples

EXPOSE 8821
CMD ["sleep", "infinity"]
