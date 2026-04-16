FROM node:20.18.3-bookworm-slim@sha256:01693d1c09e64d6117b33b9c88ee1b48249d256eb857112f836fa124272fbbdb

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        g++ \
        git \
        libasio-dev \
        libcurl4-openssl-dev \
        libsqlite3-dev \
        make \
        python3 \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch v1.2.1.2 https://github.com/CrowCpp/Crow.git /tmp/crow \
    && cd /tmp/crow \
    && git checkout 2f224d4622381ef02d47fc03d1fcbe0190f079d5 \
    && cp -r include/* /usr/local/include/ \
    && rm -rf /tmp/crow

COPY starter/ /app/
RUN cd /app && npm install --omit=dev
