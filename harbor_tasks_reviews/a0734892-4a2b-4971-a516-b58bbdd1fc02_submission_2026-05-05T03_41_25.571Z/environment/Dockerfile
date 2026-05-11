FROM rust:1.88-bookworm@sha256:af306cfa71d987911a781c37b59d7d67d934f49684058f96cf72079c3626bfe0

WORKDIR /app

# Common CLI tooling expected by many agents/harnesses.
RUN apt-get update -qq \
 && apt-get install -y -qq curl ripgrep python3 \
 && rm -rf /var/lib/apt/lists/*

COPY repo/ /app/

RUN ln -sf "$(command -v cargo)" /usr/local/bin/cargo \
 && ln -sf "$(command -v rustc)" /usr/local/bin/rustc

RUN cargo fetch --locked
