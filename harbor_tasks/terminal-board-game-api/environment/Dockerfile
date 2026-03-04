# Use Terminal-Bench Ubuntu base; do not copy tests/ or solution/ into the image.
FROM ghcr.io/laude-institute/t-bench/ubuntu-24-04:20250624

# Install Node.js 20 LTS (pinned major; task solver installs project dependencies).
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
