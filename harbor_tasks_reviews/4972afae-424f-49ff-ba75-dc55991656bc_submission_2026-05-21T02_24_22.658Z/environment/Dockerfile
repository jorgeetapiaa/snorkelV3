FROM python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

LABEL org.opencontainers.image.source="https://github.com/MissieKahsay/tb-tasks-collab"
LABEL org.opencontainers.image.revision="fix-182"
LABEL org.opencontainers.image.created="2026-05-18"
LABEL org.opencontainers.image.version="1.0.0"
LABEL org.opencontainers.image.licenses="MIT"
LABEL org.opencontainers.image.title="ddp-rank-step-noise-fingerprint-recon-go"
LABEL org.opencontainers.image.description="Terminal-Bench forensics task: DDP rank-step noise fingerprint recon (Go)"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    GOPATH=/root/go \
    GOCACHE=/root/.cache/go-build \
    PATH=/usr/local/go/bin:/root/go/bin:$PATH

RUN python -m pip install --no-cache-dir \
    pytest-json-ctrf==0.3.5 \
    pytest==8.4.1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        asciinema \
        ca-certificates \
        curl \
        tmux \
        wget \
        xz-utils && \
    rm -rf /var/lib/apt/lists/*

ARG GO_VERSION=1.22.6
ARG GO_SHA256=999805bed7d9039ec3da1a53bfbcafc13e367da52aa823cb60b68ba22d44c616
RUN curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" -o /tmp/go.tgz && \
    echo "${GO_SHA256}  /tmp/go.tgz" | sha256sum -c - && \
    tar -C /usr/local -xzf /tmp/go.tgz && \
    rm /tmp/go.tgz

COPY --chmod=755 data/ /app/data/

RUN mkdir -p /app/output
