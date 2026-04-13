FROM golang:1.22-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY task_file/go.mod task_file/
RUN cd task_file && go env -w GONOSUMDB='*' GOFLAGS='-mod=mod' && go mod download

COPY task_file/ task_file/
RUN cd task_file && go build -o payroll-server . && go run ./cmd/seed/

EXPOSE 4567
