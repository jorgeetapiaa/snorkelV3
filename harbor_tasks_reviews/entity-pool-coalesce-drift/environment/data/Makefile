CC      ?= gcc
CFLAGS  ?= -O2 -Wall -Wextra -Wno-unused-parameter -std=c11 -Ialloc -Iecs -Iselftest
LDFLAGS ?=

ALLOC_SRCS := alloc/pool.c alloc/buddy.c alloc/coalesce.c alloc/tier.c
ECS_SRCS   := ecs/entity.c ecs/world.c
SIM_SRCS   := sim/simulation.c

LIB_SRCS := $(ALLOC_SRCS) $(ECS_SRCS)

CHECK_BIN_BASIC    := build/check_alloc
CHECK_BIN_COALESCE := build/check_coalesce
SIM_BIN            := build/simulation

.PHONY: all test clean simulation

all: $(CHECK_BIN_BASIC) $(SIM_BIN)

build:
	@mkdir -p build

$(CHECK_BIN_BASIC): build selftest/check_alloc.c $(LIB_SRCS)
	$(CC) $(CFLAGS) -o $@ selftest/check_alloc.c $(LIB_SRCS) $(LDFLAGS)

$(CHECK_BIN_COALESCE): build selftest/check_coalesce.c $(LIB_SRCS)
	$(CC) $(CFLAGS) -o $@ selftest/check_coalesce.c $(LIB_SRCS) $(LDFLAGS)

$(SIM_BIN): build $(SIM_SRCS) $(LIB_SRCS)
	$(CC) $(CFLAGS) -o $@ $(SIM_SRCS) $(LIB_SRCS) $(LDFLAGS)

simulation: $(SIM_BIN)

test: $(CHECK_BIN_BASIC)
	@./$(CHECK_BIN_BASIC)
	@if [ -f selftest/check_coalesce.c ]; then \
		$(MAKE) --no-print-directory $(CHECK_BIN_COALESCE) && ./$(CHECK_BIN_COALESCE); \
	fi

clean:
	rm -rf build
