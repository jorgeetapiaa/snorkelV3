FROM public.ecr.aws/docker/library/golang:1.24-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# tmux and asciinema are required by the session harness; without either the run
# produces no recorded output. apt packages stay UNPINNED (T3 CI errors on pinned apt).
RUN apt-get update \
 && apt-get install -y --no-install-recommends tmux asciinema \
 && rm -rf /var/lib/apt/lists/*

COPY traces/ /app/traces/
COPY reference/ /app/reference/
COPY docs/ /app/docs/
