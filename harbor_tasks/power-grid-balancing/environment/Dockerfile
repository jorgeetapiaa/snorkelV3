FROM node:24.14.1-slim@sha256:b506e7321f176aae77317f99d67a24b272c1f09f1d10f1761f2773447d8da26c

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/power-grid-balancing-verifier \
  && /opt/power-grid-balancing-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5 \
    requests==2.32.3

ENV PATH="/opt/power-grid-balancing-verifier/bin:${PATH}"

RUN mkdir -p /app/runtime /app/src
COPY package.json /app/package.json
COPY src /app/src
COPY docs /app/docs
COPY schemas /app/schemas
COPY examples /app/examples

EXPOSE 8799
CMD ["sleep", "infinity"]
