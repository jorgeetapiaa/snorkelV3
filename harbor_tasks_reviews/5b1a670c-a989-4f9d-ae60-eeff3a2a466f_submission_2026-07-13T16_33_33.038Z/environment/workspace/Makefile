GO = go
GOBUILD = $(GO) build -C /workspace -o bin/ballistic-lab ./cmd/ballistic-lab

.PHONY: all clean

all: bin/ballistic-lab

bin/ballistic-lab: cmd/ballistic-lab/main.go
	mkdir -p bin
	$(GOBUILD)

clean:
	rm -f bin/ballistic-lab
