FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/caravan-verifier \
  && /opt/caravan-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/caravan-verifier/bin:${PATH}"

COPY package.json /app/package.json
COPY bazaar-engine/ /app/bazaar-engine/
COPY field-guide/ /app/field-guide/
COPY schemas/ /app/schemas/
COPY campaigns/ /app/campaigns/
COPY examples/ /app/examples/
COPY --chmod=0755 tools/replay-bazaar /app/tools/replay-bazaar

CMD ["sleep", "infinity"]
