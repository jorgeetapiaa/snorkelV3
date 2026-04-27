FROM node:22.14.0-bookworm-slim@sha256:1c18d9ab3af4585870b92e4dbc5cac5a0dc77dd13df1a5905cea89fc720eb05b

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends imagemagick=8:6.9.11.60+dfsg-1.6+deb12u8 librsvg2-bin=2.54.7+dfsg-1~deb12u1 \
    && rm -rf /var/lib/apt/lists/*

COPY app/package.json /app/package.json
RUN npm install

COPY app/ /app/

CMD ["bash", "-lc", "sleep infinity"]
