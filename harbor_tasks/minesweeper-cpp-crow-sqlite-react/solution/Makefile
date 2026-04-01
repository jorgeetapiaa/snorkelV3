CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic -pthread
INCLUDES := -I/app -I/usr/local/include

.PHONY: all clean

all: server demo

server: src/server.cpp src/engine.cpp src/db.cpp src/engine.hpp src/db.hpp src/types.hpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/server.cpp src/engine.cpp src/db.cpp -lsqlite3 -o /app/server

demo: src/demo.cpp src/engine.hpp src/types.hpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/demo.cpp -lcurl -o /app/demo

clean:
	rm -f /app/server /app/demo
