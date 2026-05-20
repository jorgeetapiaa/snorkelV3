FROM debian:bookworm-slim@sha256:f9c6a2fd2ddbc23e336b6257a5245e31f996953ef06cd13a59fa0a1df2d5c252

ENV DEBIAN_FRONTEND=noninteractive

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        asciinema \
        binutils \
        ca-certificates \
        g++ \
        make \
        nlohmann-json3-dev \
        python3 \
        python3-venv \
        tmux; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/verifier \
    && /opt/verifier/bin/pip install --no-cache-dir \
        pytest==8.4.1 \
        pytest-json-ctrf==0.3.5 \
        jsonschema==4.23.0

ENV PATH="/opt/verifier/bin:${PATH}"

WORKDIR /app

COPY data/      /app/data/
COPY docs/      /app/docs/
COPY schemas/   /app/schemas/
COPY examples/  /app/examples/

CMD ["/bin/bash"]
