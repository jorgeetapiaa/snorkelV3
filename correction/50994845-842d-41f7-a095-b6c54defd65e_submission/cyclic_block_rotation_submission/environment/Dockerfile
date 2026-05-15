FROM python:3.13-slim-bookworm

WORKDIR /app

# Install system dependencies required for uv and Python tooling.
# We intentionally do NOT pin exact Debian package versions here,
# as those can vary across environments.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
  && rm -rf /var/lib/apt/lists/*

# Install uv with a pinned version
RUN curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh \
  && ln -s /root/.local/bin/uv /usr/local/bin/uv

# We intentionally do not install pytest or other test dependencies here.
# They are installed on-demand by /tests/test.sh using uv with pinned versions.

