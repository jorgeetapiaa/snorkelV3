# CLI contract

## Runtime (agent environment)

- `allow_internet = false`: no `apt-get`, `curl`, `wget`, or runtime package installs.
- Prebuilt release CLIs: `/app/bin/jws-ingest`, `/app/bin/jws-export`.
- .NET 8 SDK/runtime is at `/usr/share/dotnet` (`DOTNET_ROOT`, on `PATH`). NuGet cache is in the image under `/root/.nuget`.
- After editing C# under `/app/src`, rebuild offline with:

  `bash /app/scripts/rebuild.sh`

  (runs `dotnet restore` then publishes both CLIs to `/app/bin` with `--no-restore`.)

- `/app/scripts/build.sh` only verifies `/app/bin/jws-ingest` and `/app/bin/jws-export` exist; it does not compile.
- Normative behavior index: `/app/docs/behavior-register.md`.

## jws-ingest

```
jws-ingest --db PATH --events PATH [--profile PATH] [--migrations PATH]
```

Defaults: `--profile /app/config/jws-profile.json`, `--migrations /app/migrations`.

Decodes all lines, sorts by ascending `event_seq`, applies in one SQLite transaction (`/app/docs/key-rotation-rules.md`). Idempotent on raw file SHA-256.

Exit `0` on success. On bad `line_crc`, schema violation, duplicate `event_seq`, or mixed `tenant_id`: exit `1`, roll back the transaction, persist **no** rows from that file (no silent duplicate skip).

## jws-export

```
jws-export --db PATH --tenant-id ID [--out PATH] [--profile PATH] [--migrations PATH]
```

Default `--out`: `/app/output/jws-rotation-audit.json`.

Exit 0 on success. Exit 1 if tenant has no ingested data.
