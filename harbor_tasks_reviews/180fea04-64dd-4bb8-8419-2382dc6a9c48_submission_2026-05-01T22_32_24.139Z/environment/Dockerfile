FROM mcr.microsoft.com/dotnet/sdk:8.0-bookworm-slim@sha256:a9330090b730c2abde8f3f43b3d1e24e4b8cba028de7bab1a7fdcd50cb7a3b7e

WORKDIR /app/hydronet

RUN apt-get update && apt-get install -y \
    gcc \
    wget \
    xz-utils \
    libxml2 \
    && rm -rf /var/lib/apt/lists/*

RUN wget -qO /tmp/ldc.tar.xz \
    https://github.com/ldc-developers/ldc/releases/download/v1.39.0/ldc2-1.39.0-linux-x86_64.tar.xz && \
    tar -xf /tmp/ldc.tar.xz -C /opt && \
    rm /tmp/ldc.tar.xz && \
    ln -s /opt/ldc2-1.39.0-linux-x86_64/bin/ldc2 /usr/local/bin/ldc2 && \
    ln -s /opt/ldc2-1.39.0-linux-x86_64/bin/dub /usr/local/bin/dub

RUN mkdir -p /app/hydronet/litedb-cli
COPY litedb-cli.csproj /app/hydronet/litedb-cli/litedb-cli.csproj
RUN cd /app/hydronet/litedb-cli && dotnet restore

COPY Program.cs /app/hydronet/litedb-cli/Program.cs

COPY source/ /app/hydronet/source/

RUN mkdir -p /app/hydronet/data
COPY network.json /app/hydronet/data/network.json
COPY materials.json /app/hydronet/data/materials.json

RUN mkdir -p /app/hydronet/output /app/hydronet/bin
