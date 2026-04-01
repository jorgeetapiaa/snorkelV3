FROM python:3.13.2-slim-bookworm

WORKDIR /app

# Copy mocked API server (environment-owned, not test-owned)
COPY app/api_server.py /app/api_server.py

# Install system dependencies with version pins for reproducibility
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl=7.88.1-10+deb12u14 \
        ca-certificates=20230311+deb12u1 \
    && rm -rf /var/lib/apt/lists/*

# Install Go 1.22 (modernc.org/sqlite@v1.29.0 requires Go 1.20+)
RUN curl -fsSL https://go.dev/dl/go1.22.5.linux-amd64.tar.gz \
    | tar -C /usr/local -xz
ENV PATH="/usr/local/go/bin:${PATH}"

# Pre-initialize Go module with SQLite dependency for solution
RUN go mod init app && go get modernc.org/sqlite@v1.29.0
