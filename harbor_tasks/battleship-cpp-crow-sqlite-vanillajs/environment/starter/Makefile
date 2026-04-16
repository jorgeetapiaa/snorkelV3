CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic -pthread
INCLUDES := -I/usr/local/include

.PHONY: all clean

all: server

server: src/server.cpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/server.cpp -lsqlite3 -lpthread -o /app/server

clean:
	rm -f /app/server
