FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

ENV NODE_ENV=production
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  python3 \
  python3-venv \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/genome-lab-verifier \
  && /opt/genome-lab-verifier/bin/pip install --no-cache-dir \
    --no-deps \
    iniconfig==2.1.0 \
    packaging==25.0 \
    pluggy==1.6.0 \
    pygments==2.19.2 \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/genome-lab-verifier/bin:${PATH}"

COPY package.json /app/package.json
COPY lab-protocol/ /app/lab-protocol/
COPY reference/ /app/reference/

CMD ["sleep", "infinity"]
