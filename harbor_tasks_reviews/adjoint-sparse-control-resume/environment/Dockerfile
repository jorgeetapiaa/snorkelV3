FROM rust:1.83.0-slim-bookworm@sha256:540c902e99c384163b688bbd8b5b8520e94e7731b27f7bd0eaa56ae1960627ab

# Packaged CLI installs to /app/bin/phase-entry (see install step below).

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates=20230311+deb12u1 \
    python3=3.11.2-1+b1 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY Cargo.toml /app/Cargo.toml
COPY crates /app/crates
COPY apps /app/apps
COPY data /app/data
COPY config /app/config
COPY docs /app/docs

RUN cargo build --release

RUN mkdir -p /app/bin /app/output \
  && install -m755 /app/target/release/phase-entry /app/bin/phase-entry

WORKDIR /app
