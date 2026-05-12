FROM rust:1.78-bookworm@sha256:5907e96b0293eb53bcc8f09b4883d71449808af289862950ede9a0e3cca44ff5

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates bash python3 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app
