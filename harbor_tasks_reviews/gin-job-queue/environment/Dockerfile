FROM golang:1.22.12-bookworm

RUN apt-get update && apt-get install -y sqlite3 gcc && rm -rf /var/lib/apt/lists/*

COPY input/ /app/

WORKDIR /app

RUN go mod download
RUN CGO_ENABLED=1 go build -o /app/bin/server ./cmd/server

RUN mkdir -p /logs/verifier /app/data

CMD ["sleep", "infinity"]
