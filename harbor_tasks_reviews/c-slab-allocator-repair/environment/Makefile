CC      = gcc
CFLAGS  = -Wall -Wextra -g -O1 -I./include
LDFLAGS = -lpthread

SRCDIR  = src
TESTDIR = testprograms
BINDIR  = bin

SRCS = $(SRCDIR)/slab.c \
       $(SRCDIR)/buddy.c \
       $(SRCDIR)/magazine.c \
       $(SRCDIR)/canary.c \
       $(SRCDIR)/stats.c \
       $(SRCDIR)/arena.c \
       $(SRCDIR)/pool.c

OBJS = $(SRCS:.c=.o)

TESTS = $(BINDIR)/alloctest_basic \
        $(BINDIR)/alloctest_canary \
        $(BINDIR)/alloctest_leak \
        $(BINDIR)/alloctest_stats \
        $(BINDIR)/alloctest_threaded \
        $(BINDIR)/alloctest_all

.PHONY: all clean test

all: $(BINDIR) $(TESTS)

$(BINDIR):
	mkdir -p $(BINDIR)

$(SRCDIR)/%.o: $(SRCDIR)/%.c
	$(CC) $(CFLAGS) -c -o $@ $<

$(BINDIR)/alloctest_basic: $(TESTDIR)/alloctest_basic.c $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(BINDIR)/alloctest_canary: $(TESTDIR)/alloctest_canary.c $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(BINDIR)/alloctest_leak: $(TESTDIR)/alloctest_leak.c $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(BINDIR)/alloctest_stats: $(TESTDIR)/alloctest_stats.c $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(BINDIR)/alloctest_threaded: $(TESTDIR)/alloctest_threaded.c $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(BINDIR)/alloctest_all: $(TESTDIR)/alloctest_all.c
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

clean:
	rm -rf $(BINDIR) $(SRCDIR)/*.o

test: all
	./$(BINDIR)/alloctest_all
