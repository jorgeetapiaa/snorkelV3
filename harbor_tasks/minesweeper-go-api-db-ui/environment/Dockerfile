# Use Terminal-Bench base; do not copy tests/ or solution/ into the image.
FROM golang:1.23.2-bookworm

WORKDIR /app

# Copy starter UI for agent to edit (starter/cmd/tui/main.go)
COPY starter/ /app/

# Install curl with version pin for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
    && rm -rf /var/lib/apt/lists/*
