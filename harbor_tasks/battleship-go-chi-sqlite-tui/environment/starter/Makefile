.PHONY: all server cli tui clean

all: server cli tui

server:
	CGO_ENABLED=1 go build -o /app/server ./cmd/server

cli:
	CGO_ENABLED=1 go build -o /app/game-cli ./cmd/cli

tui:
	CGO_ENABLED=1 go build -o /app/game-tui ./cmd/tui

clean:
	rm -f /app/server /app/game-cli /app/game-tui
