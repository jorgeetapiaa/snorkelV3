FROM python:3.11-slim-bookworm

ENV PATH="/usr/local/go/bin:${PATH}"
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asciinema \
        ca-certificates \
        golang-go \
        tmux \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /usr/local/go/bin \
    && ln -sf /usr/bin/go /usr/local/go/bin/go \
    && ln -sf /usr/bin/gofmt /usr/local/go/bin/gofmt \
    && ln -sf /usr/bin/go /usr/local/bin/go \
    && ln -sf /usr/bin/gofmt /usr/local/bin/gofmt

RUN python -m pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

COPY task_file/ /app/task_file/
RUN mkdir -p /app/task_file/output_data
