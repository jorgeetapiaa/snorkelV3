FROM golang:1.22-bookworm@sha256:3d699e4d15d0f8f13c9195c0632a16702b8cbdece2955af1c23b37ae5d55a253
WORKDIR /app/src

RUN apt-get update -qq && \
    apt-get install -y -qq python3.11 python3.11-venv curl ca-certificates psmisc tmux asciinema && \
    python3.11 -m venv /opt/verifier-venv && \
    /opt/verifier-venv/bin/pip install --no-cache-dir pytest==8.3.4 requests==2.32.3 && \
    rm -rf /var/lib/apt/lists/*

COPY task_file/src/ .
RUN go mod tidy && go build -o /app/server .

RUN rm -rf /tmp/solve* /tmp/test*

WORKDIR /app
EXPOSE 8080
