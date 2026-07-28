FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/hatchery-verifier \
  && /opt/hatchery-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/hatchery-verifier/bin:${PATH}"

# Unprivileged account used to run the submitted keeper policy during grading.
# The policy only ever needs to read the world-readable game assets, so it runs
# as this account and cannot reach the hidden campaigns or mutate protected state.
RUN useradd --system --uid 4001 --create-home --home-dir /home/keeper \
  --shell /usr/sbin/nologin keeper

COPY package.json /app/package.json
COPY hatchery/ /app/hatchery/
COPY tools/ /app/tools/
COPY keeper-guide/ /app/keeper-guide/
COPY schemas/ /app/schemas/
COPY campaigns/ /app/campaigns/

CMD ["sleep", "infinity"]
