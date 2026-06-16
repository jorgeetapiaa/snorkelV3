FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383
LABEL harbor.rebuild="8"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends python3-pip tmux asciinema && \
    pip3 install --no-cache-dir --break-system-packages pytest==8.4.1 pytest-json-ctrf==0.3.5 requests==2.32.3 && \
    rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json /app/
RUN npm ci

COPY db/schema.prisma /app/prisma/schema.prisma
RUN node_modules/.bin/prisma generate

COPY api /app/api
COPY config /app/config
COPY db /app/db
COPY frontend /app/frontend
COPY models /app/models
COPY repositories /app/repositories
COPY services /app/services
COPY types /app/types
COPY utils /app/utils
COPY app.ts playwright.config.ts server.ts /app/

RUN cd /app/frontend && npm ci && node_modules/.bin/vite build

ENV DATABASE_URL="file:/app/data/booking.db"
RUN mkdir -p /app/data && \
    node_modules/.bin/prisma db push --skip-generate && \
    node_modules/.bin/tsx /app/db/seed.ts
