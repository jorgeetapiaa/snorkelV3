FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/lighthouse-verifier \
  && /opt/lighthouse-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/lighthouse-verifier/bin:${PATH}"

COPY package.json /app/package.json
COPY lighthouse/ /app/lighthouse/
COPY tools/ /app/tools/
COPY keeper-protocol/ /app/keeper-protocol/
COPY field-guide/ /app/field-guide/
COPY voyages/ /app/voyages/
COPY examples/ /app/examples/

CMD ["sleep", "infinity"]
