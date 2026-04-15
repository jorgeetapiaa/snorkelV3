.PHONY: build run clean reset

build:
	go build -o bin/server ./cmd/server

run: build
	./bin/server

clean:
	rm -f bin/server data/queue.db

reset:
	rm -f data/queue.db
	go run scripts/reset_db.go
