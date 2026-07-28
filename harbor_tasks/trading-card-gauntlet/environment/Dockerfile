FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/trading-card-verifier \
  && /opt/trading-card-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5 \
    requests==2.32.3

ENV PATH="/opt/trading-card-verifier/bin:${PATH}"

RUN mkdir -p /app/runtime /app/cardstack
COPY package.json /app/package.json
COPY cardstack /app/cardstack
COPY guide /app/guide
COPY contracts /app/contracts
COPY samples /app/samples

EXPOSE 8843
CMD ["sleep", "infinity"]
