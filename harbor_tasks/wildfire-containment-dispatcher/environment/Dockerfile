FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/breakline-verifier \
  && /opt/breakline-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/breakline-verifier/bin:${PATH}"

COPY package.json /app/package.json
COPY emberline/ /app/emberline/
COPY tools/ /app/tools/
COPY incident-protocol/ /app/incident-protocol/
COPY field-guide/ /app/field-guide/
COPY burn-days/ /app/burn-days/
COPY examples/ /app/examples/

CMD ["sleep", "infinity"]
