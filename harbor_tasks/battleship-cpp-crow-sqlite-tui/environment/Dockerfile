FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates=20230311+deb12u1 \
        curl=7.88.1-10+deb12u14 \
        g++=4:12.2.0-3 \
        libasio-dev=1:1.22.1-1 \
        libcurl4-openssl-dev=7.88.1-10+deb12u14 \
        libsqlite3-dev=3.40.1-2+deb12u2 \
        make=4.3-4.1 \
        python3=3.11.2-1+b1 \
    && rm -rf /var/lib/apt/lists/*

# Crow header-only library is vendored at environment/crow_include/
# (Crow v1.2.1.2 commit 2f224d4622381ef02d47fc03d1fcbe0190f079d5).
COPY crow_include/ /usr/local/include/

COPY starter/ /app/
RUN cd /app && npm install --omit=dev
