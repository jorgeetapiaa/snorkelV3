.PHONY: all clean

all:
	mvn -q -DskipTests package
	install -m 755 scripts/server /app/server
	install -m 755 scripts/game-cli /app/game-cli

clean:
	rm -f /app/server /app/game-cli
	mvn -q clean || true
