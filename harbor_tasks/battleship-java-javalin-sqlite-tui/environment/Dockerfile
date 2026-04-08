# Multi-stage: copy pinned Node.js binaries into the Maven/Java image.
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb AS node-source
FROM maven:3.9.9-eclipse-temurin-21@sha256:4f991cd094285b7e67afeaab05d21bae63bfc81ac94a7c2527dff13851d3188c

WORKDIR /app

COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

COPY starter/pom.xml /app/pom.xml
COPY starter/src /app/src
RUN mvn dependency:go-offline -q

COPY starter/scripts /app/scripts
RUN chmod +x /app/scripts/*
RUN ln -sf /app/scripts/server /app/server

COPY starter/package.json /app/package.json
COPY starter/package-lock.json /app/package-lock.json
RUN cd /app && npm ci --omit=dev
COPY starter/game-tui.js /app/game-tui.js
COPY starter/lib /app/lib
