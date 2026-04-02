CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic -pthread
INCLUDES := -I/usr/local/include

.PHONY: all clean

all: server game-cli

server: src/server.cpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/server.cpp -lsqlite3 -lpthread -o /app/server

game-cli: src/cli.cpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/cli.cpp -lcurl -lpthread -o /app/game-cli

clean:
	rm -f /app/server /app/game-cli
