FROM rust:1.87-slim-bookworm@sha256:437507c3e719e4f968033b88d851ffa9f5aceeb2dcc2482cc6cb7647811a55eb AS builder

WORKDIR /build
COPY rust_store/ /build/rust_store/
RUN cd /build/rust_store && cargo build --release

FROM python:3.13.2-slim-bookworm@sha256:6b3223eb4d93718828223966ad316909c39813dee3ee9395204940500792b740

RUN apt-get update && apt-get install -y \
    gcc \
    make \
    libcjson-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /build/rust_store/target/release/libsplice_store.so /usr/local/lib/
RUN ldconfig && mkdir -p /app/lib && ln -s /usr/local/lib/libsplice_store.so /app/lib/libsplice_store.so

WORKDIR /app
COPY app/ /app/
