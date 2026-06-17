#!/usr/bin/env bash
set -euo pipefail

dotnet restore /app/JwsRotationAudit.sln
dotnet publish /app/src/JwsIngest/JwsIngest.csproj -c Release -o /app/bin --no-restore
dotnet publish /app/src/JwsExport/JwsExport.csproj -c Release -o /app/bin --no-restore

for bin in jws-ingest jws-export; do
  test -x "/app/bin/${bin}" || { echo "missing /app/bin/${bin} after rebuild" >&2; exit 1; }
done
