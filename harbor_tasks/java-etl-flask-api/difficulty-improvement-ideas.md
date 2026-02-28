# Difficulty Improvement Ideas for `java-etl-flask-api`

This document lists practical ways to make `java-etl-flask-api` harder while keeping it aligned with the style of `cli-api-fetch-to-csv`.

## Baseline inspiration from `cli-api-fetch-to-csv`

`cli-api-fetch-to-csv` is strong because it combines:
- strict output contract,
- pagination + dedup correctness,
- anti-cheating checks via API request stats,
- edge-case data (nulls, duplicates, special characters),
- environment-behavior checks (`API_BASE_URL`, output dir recreation),
- some implementation constraints.

The Java task currently has most of this baseline, but it can be pushed further with the options below.

## 1) Add explicit error-handling requirements (high impact)

### Idea
Require robust behavior for non-200 responses, malformed JSON, and timeouts:
- retry transient failures (`429`, `500`, `502`, `503`, `504`) with backoff,
- fail fast on persistent errors with clear stderr message,
- ignore/skip malformed user records instead of crashing.

### Why it increases difficulty
- Forces resilient network client logic, not just happy-path parsing.
- Adds control-flow complexity and clearer production realism.

### Test additions
- Add API modes in `tests/api_server.py` that intentionally return transient errors for one page.
- Assert retries happened (new counter in `/api/__stats`).
- Assert final CSV is still correct after transient failures.

## 2) Enforce stable deterministic output beyond row sorting (high impact)

### Idea
Add stricter deterministic formatting requirements:
- all counts must be plain base-10 integers with no spaces,
- UTF-8 output,
- exactly one trailing newline, never extra whitespace,
- deterministic handling for empty strings and missing keys.

### Why it increases difficulty
- Eliminates many sloppy-but-passing implementations.
- Requires careful serialization and output hygiene.

### Test additions
- Byte-level checks on CSV content.
- Additional cases with unicode names and mixed null/missing fields.

## 3) Increase data-model complexity for aggregation (high impact)

### Idea
Expand activity semantics:
- include nested metadata (`device`, `region`, optional fields),
- include duplicate activity events by `event_id` that must be deduped globally,
- include unknown activity types that must be ignored.

### Why it increases difficulty
- Introduces second-level dedup logic and more nuanced transform rules.
- Reduces chance of brute-force hardcoding.

### Test additions
- Seed duplicated `event_id` across pages and users.
- Assert exact counts after dedup.

## 4) Require multi-endpoint integration (high impact)

### Idea
Move from one endpoint to two or three:
- `/api/activities?page=N`,
- `/api/users` for canonical names/status,
- optional `/api/activity-types` mapping.

### Why it increases difficulty
- Requires join logic and conflict resolution across datasets.
- Closer to real ETL complexity.

### Test additions
- Verify both/all endpoints were called using stats counters.
- Add conflict scenarios (user active in one source, inactive in another) and define precedence.

## 5) Add temporal filtering/windowing rules (medium-high impact)

### Idea
Only count activities in a specified inclusive UTC range, passed via env vars:
- `FROM_TS` and `TO_TS` in ISO 8601.

### Why it increases difficulty
- Requires timestamp parsing and boundary correctness.
- Increases edge-case surface (invalid dates, timezone handling).

### Test additions
- Boundary tests (`== FROM_TS`, `== TO_TS`).
- Invalid env var format tests with expected error behavior.

## 6) Add CLI argument contract (medium impact)

### Idea
Require the program to accept runtime flags:
- `--output <path>`,
- `--min-total <n>`,
- `--include-inactive` (optional feature flag).

### Why it increases difficulty
- Adds argument parsing and validation paths.
- Encourages more generalizable solutions.

### Test additions
- Execute multiple runs with different flags.
- Verify output path and row filtering change correctly.

## 7) Add implementation constraints similar to PHP `fputcsv` pressure (medium impact)

### Idea
For Java, require using a standard CSV library (for example Apache Commons CSV) or a provided helper class, rather than ad-hoc string joins.

### Why it increases difficulty
- Prevents fragile manual CSV construction.
- Tests deeper implementation quality, not just output on one dataset.

### Test additions
- Keep behavioral CSV checks.
- Optionally add source inspection checks for required API/library usage patterns.

## 8) Add larger dataset/performance expectations (medium impact)

### Idea
Use significantly more paginated data and set a practical runtime bound.

### Why it increases difficulty
- Penalizes inefficient repeated scans and poor memory handling.
- Encourages streaming/efficient aggregation logic.

### Test additions
- Generate larger fixture data in `api_server.py`.
- Add timing guardrail in tests (with generous threshold to avoid flakiness).

## 9) Strengthen anti-cheating signals (medium impact)

### Idea
Add richer verifier-only variability:
- randomized page order token,
- per-run data perturbations (while preserving deterministic expected result),
- hidden “canary” users only returned on later pages.

### Why it increases difficulty
- Harder to pass with static/hardcoded outputs.
- Forces genuine API-driven ETL behavior.

### Test additions
- Validate that all expected user IDs are found each run.
- Assert minimum request counts and endpoint coverage.

## 10) Make instruction-to-test coverage tighter (quality + difficulty)

### Idea
Every new behavior in tests should be explicitly stated in `instruction.md` and vice versa.

### Why it increases difficulty
- Allows adding harder checks without ambiguity.
- Keeps task challenging but fair.

### Test additions
- Add explicit docstrings per behavior and maintain parity checklist.

## Recommended upgrade path

If you want to increase difficulty without making the task unwieldy, implement in this order:

1. Error handling + retries (`#1`)
2. Multi-endpoint integration (`#4`)
3. Event-level dedup and richer aggregation rules (`#3`)
4. Temporal filtering (`#5`)
5. Stronger anti-cheating variability (`#9`)

This sequence preserves the original `cli-api-fetch-to-csv` spirit while making the Java task substantially less trivial.
