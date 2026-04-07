CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O2 -I/usr/local/include -I/app/src
LDFLAGS_SERVER = -lsqlite3 -lpthread
LDFLAGS_DEMO = -lpthread

SERVER_SRCS = src/server.cpp src/engine.cpp src/db.cpp
DEMO_SRCS = src/demo.cpp

.PHONY: all server demo clean

all: server demo

server: $(SERVER_SRCS)
	$(CXX) $(CXXFLAGS) -o /app/server $(SERVER_SRCS) $(LDFLAGS_SERVER)

demo: $(DEMO_SRCS)
	$(CXX) $(CXXFLAGS) -o /app/demo $(DEMO_SRCS) $(LDFLAGS_DEMO)

clean:
	rm -f /app/server /app/demo
