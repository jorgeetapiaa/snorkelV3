FROM debian:bullseye-slim@sha256:4333240150a6924f878e05ec2c998aec95238010e0e4d2fec6161c90128c4652

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates=20210119 \
        coreutils=8.32-4+b1 \
        openjdk-17-jdk=17.0.18+8-1~deb11u1 && \
    rm -rf /var/lib/apt/lists/*