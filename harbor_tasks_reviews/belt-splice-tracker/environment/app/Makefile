CC      = gcc
CFLAGS  = -Wall -Wextra -O2 -I/app/include $(shell pkg-config --cflags libcjson 2>/dev/null)
LDFLAGS = -L/usr/local/lib -lsplice_store -lm $(shell pkg-config --libs libcjson 2>/dev/null)

SRCS    = $(wildcard /app/src/*.c)
OBJS    = $(SRCS:.c=.o)
TARGET  = /app/bin/splice-tracker

.PHONY: all clean

all: /app/bin $(TARGET)

/app/bin:
	mkdir -p /app/bin

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

/app/src/%.o: /app/src/%.c
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) $(TARGET)
