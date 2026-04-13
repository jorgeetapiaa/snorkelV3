FROM golang:1.22-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/task_file

COPY task_file/go.mod ./
RUN go env -w GONOSUMDB='*' GOFLAGS='-mod=mod' && go mod download

COPY task_file/ ./
RUN go build -o payroll-server .
RUN go run ./cmd/seed/

WORKDIR /app
EXPOSE 4567
