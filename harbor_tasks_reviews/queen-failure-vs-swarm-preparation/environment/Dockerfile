FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383 AS node-runtime

FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

WORKDIR /app

ENV NODE_ENV=development
ENV MONGOMS_VERSION=7.0.14
ENV MONGOMS_DISTRO=ubuntu-22.04

COPY --from=node-runtime /usr/local/ /usr/local/

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
      asciinema \
      ca-certificates \
      libcurl4 \
      procps \
      tmux \
  && python -m pip install --no-cache-dir \
      pytest==8.4.1 \
      pytest-json-ctrf==0.3.5 \
  && rm -rf /var/lib/apt/lists/*

COPY app/package.json app/package-lock.json /app/

RUN npm ci \
  && node -e "import { MongoBinary } from 'mongodb-memory-server-core'; await MongoBinary.getPath();"

COPY app/ /app/
COPY --chmod=0755 start-services.sh /usr/local/bin/start-services.sh

ENTRYPOINT ["/usr/local/bin/start-services.sh"]
CMD ["sleep", "infinity"]
