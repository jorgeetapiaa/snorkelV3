CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O2 -I/usr/local/include -I/app/src
LDFLAGS_SERVER = -lpthread
LDFLAGS_DEMO =

.PHONY: all server demo clean

all: server demo

server: src/server.cpp
	$(CXX) $(CXXFLAGS) -o /app/server src/server.cpp $(LDFLAGS_SERVER)

demo: src/demo.cpp
	$(CXX) $(CXXFLAGS) -o /app/demo src/demo.cpp $(LDFLAGS_DEMO)

clean:
	rm -f /app/server /app/demo
