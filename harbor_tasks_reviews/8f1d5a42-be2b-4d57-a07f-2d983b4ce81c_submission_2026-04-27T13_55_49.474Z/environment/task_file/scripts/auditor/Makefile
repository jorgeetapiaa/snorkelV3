CC      = gcc
CFLAGS  = -Wall -Wextra -O2 -std=c11
SRCS    = src/main.c src/analyzer.c
TARGET  = auditor

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(SRCS) src/analyzer.h
	$(CC) $(CFLAGS) -o $@ $(SRCS)

clean:
	rm -f $(TARGET)
