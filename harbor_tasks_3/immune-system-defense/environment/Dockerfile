FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    asciinema \
    tmux \
 && rm -rf /var/lib/apt/lists/*

COPY package.json /app/package.json
COPY sim/ /app/sim/
COPY scenarios/ /app/scenarios/
COPY field-guide/ /app/field-guide/
COPY save/ /app/save/
COPY --chmod=0755 bin/immune /app/bin/immune

CMD ["sleep", "infinity"]
