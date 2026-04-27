FROM golang:1.23.4-bookworm@sha256:95db116434e3f21a2a15600ffc7169bf380c6bfd021b154d106fcb346721c277

WORKDIR /app

RUN apt-get update && apt-get install -y \
        ca-certificates=20230311 \
        xxd=2:9.0.1378-* \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/data /app/data/files /app/output /app/src /app/bin

COPY app/gendata /app/gendata
RUN cd /app/gendata && go build -o /tmp/gendata . && /tmp/gendata && rm -rf /app/gendata /tmp/gendata

CMD ["bash"]
