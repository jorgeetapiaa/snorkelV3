# Builder uses Debian + apt SDK (avoids slow/stuck single-layer MCR dotnet/sdk pull).
FROM debian:bookworm-slim@sha256:0104b334637a5f19aa9c983a91b54c89887c0984081f2068983107a6f6c21eeb AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        wget \
    && wget -q https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb -O /tmp/packages-microsoft-prod.deb \
    && dpkg -i /tmp/packages-microsoft-prod.deb \
    && rm -f /tmp/packages-microsoft-prod.deb \
    && apt-get update \
    && apt-get install -y --no-install-recommends dotnet-sdk-8.0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app/ /app/

ENV DOTNET_CLI_TELEMETRY_OPTOUT=1
ENV DOTNET_NOLOGO=1

RUN mkdir -p /app/data /app/output /app/bin \
    && dotnet restore /app/JwsRotationAudit.sln \
    && dotnet publish /app/src/JwsIngest/JwsIngest.csproj -c Release -o /app/bin --no-restore \
    && dotnet publish /app/src/JwsExport/JwsExport.csproj -c Release -o /app/bin --no-restore

FROM mcr.microsoft.com/dotnet/sdk:8.0-bookworm-slim@sha256:f42dfe2bdde3b2aa499fea5ba12fe4de8e31e43d386d2178623243e51ee0f67f

LABEL org.opencontainers.image.title="csharp-jws-key-rotation-audit-cli"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asciinema \
        ca-certificates \
        python3 \
        python3-pip \
        python3-venv \
        sqlite3 \
        tmux \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-verifier.txt /tmp/requirements-verifier.txt
RUN python3 -m venv /opt/verifier-venv \
    && /opt/verifier-venv/bin/pip install --no-cache-dir -r /tmp/requirements-verifier.txt \
    && rm -f /tmp/requirements-verifier.txt

COPY --from=builder /root/.nuget /root/.nuget
COPY --from=builder /app /app

ENV PATH="/usr/share/dotnet:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/app/bin:${PATH}"
ENV DOTNET_ROOT=/usr/share/dotnet
ENV DOTNET_CLI_TELEMETRY_OPTOUT=1
ENV DOTNET_NOLOGO=1

WORKDIR /app

RUN chmod +x /app/scripts/build.sh /app/scripts/rebuild.sh
