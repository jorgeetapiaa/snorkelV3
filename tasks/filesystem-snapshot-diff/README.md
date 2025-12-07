# Filesystem Snapshot Diff

This Terminal-Bench task validates streaming comparison of two tar.gz filesystem snapshots without full extraction, producing a deterministic JSON report at `/app/output/report.json`.

## Overview
- Inputs: `/app/snapshots/v1.tar.gz`, `/app/snapshots/v2.tar.gz`, and `/app/manifest.csv`
- Output: `/app/output/report.json` (deterministic ordering, strict schema)
- Behavior: Detect added/removed/changed/renamed paths and metadata-only changes (timestamp/permissions/ownership). Validate manifest (missing/extra/size/hash). No privileged ops.

## Run

Oracle (reference solution):
```zsh
uv run tb run --task-id "filesystem-snapshot-diff" --agent oracle
```

Quality checks:
```zsh
uv run tb tasks check filesystem-snapshot-diff --model openai/@openai-tbench/gpt-5
```

Terminus agents (example):
```zsh
uv run tb run --task-id "filesystem-snapshot-diff" --agent terminus --model openai/@openai-tbench/gpt-5
uv run tb run --task-id "filesystem-snapshot-diff" --agent terminus --model anthropic/claude-3-5-sonnet
```

## Notes
- The image includes only fixtures; tests and the solution are not copied into the image per guidelines.
- Deterministic JSON: arrays are explicitly ordered; SHA256 hashes are lowercase 64-char hex.
- Exit codes: non-zero on unrecoverable input errors (e.g., missing archives).
