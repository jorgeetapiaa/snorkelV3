.PHONY: all build server cli clean run

GOFLAGS := -ldflags="-s -w"

all: build

build: server cli

server:
	go build $(GOFLAGS) -o bin/kvstore-server ./cmd/server

cli:
	go build $(GOFLAGS) -o bin/kvstore-cli ./cmd/cli

run: server
	./bin/kvstore-server -config /app/conf/kvstore.conf

clean:
	rm -rf bin/

test: build
	./bin/kvstore-server -config /app/conf/kvstore.conf &
	sleep 1
	./bin/kvstore-cli PING
	kill %1 2>/dev/null || true
