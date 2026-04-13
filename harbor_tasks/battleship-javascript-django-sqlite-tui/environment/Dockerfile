# Multi-stage: copy pinned Node.js binaries into the Python image.
FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb AS node-source
FROM python:3.13.2-slim-bookworm@sha256:0b3498e251759df85a00474be7d3b791d6abe1600ce3531a649e42964749655f

WORKDIR /app

COPY --from=node-source /usr/local/bin/node /usr/local/bin/node
COPY --from=node-source /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

COPY starter/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY starter/package.json /app/package.json
COPY starter/package-lock.json /app/package-lock.json
RUN cd /app && npm ci --omit=dev
COPY starter/game-tui.js /app/game-tui.js
COPY starter/api-reference.md /app/api-reference.md
COPY starter/lib /app/lib
