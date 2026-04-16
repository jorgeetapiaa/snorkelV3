FROM node:20.20.2-bookworm-slim

# Versions match Debian bookworm as of the node:20.20.2-bookworm-slim image; pin for reproducible builds.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3=3.11.2-1+b1 \
    python3-pip=23.0.1+dfsg-1 \
    python3-venv=3.11.2-1+b1 \
    sqlite3=3.40.1-2+deb12u2 \
    curl=7.88.1-10+deb12u14 \
    && rm -rf /var/lib/apt/lists/* \
    && curl -LsSf https://astral.sh/uv/0.11.6/install.sh | sh

ENV PATH="/root/.local/bin:$PATH"

WORKDIR /app

# Create required directories (no app source - solution creates it)
RUN mkdir -p /app/data /app/output /app/scripts /app/src

# Preinstall Node dependencies during image build.
COPY package.json /app/package.json
RUN npm install --omit=dev

EXPOSE 3000

CMD ["tail", "-f", "/dev/null"]
