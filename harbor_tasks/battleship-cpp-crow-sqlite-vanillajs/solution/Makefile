CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic -pthread
INCLUDES := -I/app -I/usr/local/include

.PHONY: all clean

all: server game-cli

server: src/server.cpp src/engine.cpp src/db.cpp src/engine.hpp src/db.hpp src/types.hpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/server.cpp src/engine.cpp src/db.cpp -lsqlite3 -lpthread -o /app/server

game-cli: src/cli.cpp src/types.hpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/cli.cpp -lcurl -lpthread -o /app/game-cli

clean:
	rm -f /app/server /app/game-cli
