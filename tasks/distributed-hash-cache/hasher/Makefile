.PHONY: start stop test build clean

IMAGE_NAME=hasher
CONTAINER_NAME=hasher
PORT=8082

build:
	@docker build -t $(IMAGE_NAME) .

start: build
	@if docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_NAME)$$"; then \
		echo "Hasher container is already running"; \
		exit 1; \
	fi
	@docker stop $(CONTAINER_NAME) > /dev/null 2>&1 || true
	@docker rm $(CONTAINER_NAME) > /dev/null 2>&1 || true
	@docker run -d \
		--name $(CONTAINER_NAME) \
		-p $(PORT):8082 \
		$(IMAGE_NAME)
	@sleep 2
	@if ! docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_NAME)$$"; then \
		echo "Failed to start hasher container"; \
		docker logs $(CONTAINER_NAME) 2>&1 || true; \
		docker rm $(CONTAINER_NAME) > /dev/null 2>&1 || true; \
		exit 1; \
	fi

stop:
	@docker stop $(CONTAINER_NAME) > /dev/null 2>&1 || true
	@docker rm $(CONTAINER_NAME) > /dev/null 2>&1 || true

test: stop
	@docker run --rm \
		-v $$(pwd):/app \
		-w /app \
		golang:1.25.4-alpine3.22 \
		sh -c "go mod download && go test -v ./..."

clean: stop
	@docker rmi $(IMAGE_NAME) > /dev/null 2>&1 || true
	@docker rmi $(IMAGE_NAME)-test > /dev/null 2>&1 || true

