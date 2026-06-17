# JWS key rotation audit

Ingest JSONL key publishes and signature records, export tenant audit JSON.

Normative contracts live under `/app/docs/`.

## Runtime

- CLIs: `/app/bin/jws-ingest`, `/app/bin/jws-export` (prebuilt in the image).
- Offline .NET 8 on `PATH` for `dotnet publish` after source edits; no network installs.
- SQLite database default: `/app/data/jws.db`.
