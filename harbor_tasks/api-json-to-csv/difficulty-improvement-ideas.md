# Difficulty Improvement Ideas for `api-json-to-csv`

This document lists practical ways to make `api-json-to-csv` harder while keeping it aligned with the style of similar API-to-CSV data-processing tasks.

## Baseline: What the task already has

The task currently includes:
- Single paginated endpoint (`GET /api/activities?page=N`)
- API key authentication via `X-API-Key` header
- Transient retry logic (429, 503) with first-request-per-page failures
- User deduplication across pages with activity merging (e.g., u003 on pages 2 and 3)
- Filtering inactive users
- Aggregation by activity type (login, page_view, download, logout; ignore unknown types)
- Strict CSV schema and sorting (total activity desc, user_name asc, user_id asc)
- Edge cases: empty names, CSV escaping (commas, apostrophes)
- Anti-cheating: API request count, transient retry verification, `API_BASE_URL` honored
- Output directory creation, single trailing newline

The ideas below push beyond this baseline.

## 1) Add activity-level deduplication by `event_id` (high impact)

### Idea
Introduce `event_id` on each activity. The same event may appear multiple times across pages or users (e.g., shared events, replicated data). Require deduplication by `event_id` before counting.

### Why it increases difficulty
- Adds a second-level dedup step beyond user merging.
- Agents must track seen event IDs and avoid double-counting.
- Reduces chance of naive aggregation passing.

### Test additions
- Seed duplicated `event_id` across pages and users in `api_server.py`.
- Assert exact counts after event-level dedup.
- Verify request count still indicates full pagination (no early exit).

## 2) Multi-endpoint integration (high impact)

### Idea
Add a second endpoint, e.g. `GET /api/users`, that provides canonical user metadata (name, status). The activities endpoint may return minimal user info; the script must join with `/api/users` for authoritative names and active status.

### Why it increases difficulty
- Requires join logic and conflict resolution (e.g., user active in activities, inactive in users—define precedence).
- Closer to real ETL complexity with multiple data sources.

### Test additions
- Verify both endpoints were called via stats counters.
- Add conflict scenarios and assert expected precedence in instruction.
- Test that missing users in one source are handled correctly.

## 3) Temporal filtering via env vars (medium-high impact)

### Idea
Only count activities within an inclusive UTC range. Add `FROM_TS` and `TO_TS` env vars (ISO 8601). Activities outside the range are ignored for aggregation.

### Why it increases difficulty
- Requires timestamp parsing and boundary correctness.
- Increases edge-case surface (invalid dates, timezone handling, inclusive vs exclusive boundaries).

### Test additions
- Boundary tests (`== FROM_TS`, `== TO_TS`).
- Invalid env var format tests with expected error behavior.
- Update expected counts in tests for filtered data.

## 4) Broaden error-handling requirements (medium-high impact)

### Idea
Expand beyond 429/503 to require:
- Retry on 500, 502, 504 with backoff.
- Fail fast on persistent 4xx (except 429) with clear stderr message.
- Handle malformed JSON (skip bad records or fail with message).
- Respect `Retry-After` header when present.

### Why it increases difficulty
- Forces resilient network client logic, not just happy-path parsing.
- Adds control-flow complexity and production realism.

### Test additions
- Add API modes that return transient 500/502/504 for one page.
- Assert retries occurred via stats.
- Add malformed JSON response mode and verify graceful handling.

## 5) Dynamic or configurable activity types (medium-high impact)

### Idea
Activity types are no longer fixed. Either:
- Fetch schema from `GET /api/activity-types` and output columns dynamically, or
- Accept `ACTIVITY_TYPES` env var (comma-separated) to define which types to aggregate.

### Why it increases difficulty
- Eliminates hardcoded column lists.
- Requires schema discovery or env parsing and dynamic CSV construction.

### Test additions
- Run with different activity type sets and verify correct columns and counts.
- Assert unknown types are still ignored.

## 6) Stricter deterministic output format (medium impact)

### Idea
Add byte-level requirements:
- UTF-8 encoding only.
- Exactly one trailing newline, no extra whitespace.
- Counts as plain base-10 integers with no spaces or padding.
- Deterministic handling for empty strings and missing keys.

### Why it increases difficulty
- Eliminates sloppy-but-passing implementations.
- Requires careful serialization and output hygiene.

### Test additions
- Byte-level checks on CSV content.
- Additional cases with unicode names and mixed null/missing fields.

## 7) CLI argument contract (medium impact)

### Idea
Require the script to accept runtime flags:
- `--output <path>` (override default `/app/output/user_activity.csv`),
- `--min-total <n>` (exclude users with total activity below threshold),
- `--include-inactive` (optional: include inactive users when set).

### Why it increases difficulty
- Adds argument parsing and validation paths.
- Encourages generalizable solutions.

### Test additions
- Execute multiple runs with different flags.
- Verify output path and row filtering change correctly.

## 8) Larger dataset and performance expectations (medium impact)

### Idea
Use significantly more paginated data (e.g., 50+ pages, 100+ users) and set a practical runtime bound (e.g., must complete within 60 seconds).

### Why it increases difficulty
- Penalizes inefficient repeated scans and poor memory handling.
- Encourages streaming or efficient aggregation logic.

### Test additions
- Generate larger fixture data in `api_server.py`.
- Add timing guardrail in tests (generous threshold to avoid flakiness).

## 9) Strengthen anti-cheating signals (medium impact)

### Idea
Add richer verifier-only variability:
- Randomized page order token (API returns pages in non-sequential order unless requested correctly),
- Per-run data perturbations (e.g., different user IDs, same expected structure),
- Hidden "canary" users only returned on later pages.

### Why it increases difficulty
- Harder to pass with static/hardcoded outputs.
- Forces genuine API-driven ETL behavior.

### Test additions
- Validate that all expected user IDs are found each run.
- Assert minimum request counts and endpoint coverage.

## 10) Nested metadata and optional fields (medium impact)

### Idea
Expand activity schema with nested metadata:
- `device`, `region`, `session_id` as optional fields.
- Require handling of missing or null nested values.
- Optionally aggregate by device or region (add columns or filters).

### Why it increases difficulty
- Introduces deeper JSON parsing and null-handling.
- Reduces brute-force hardcoding.

### Test additions
- Seed activities with mixed presence of optional fields.
- Assert correct handling of null/missing nested values.

## 11) Rate limiting with Retry-After (medium impact)

### Idea
When the API returns 429, it may include a `Retry-After` header (seconds). Require the script to honor this header instead of fixed backoff when present.

### Why it increases difficulty
- Adds header parsing and adaptive backoff logic.
- More realistic rate-limit handling.

### Test additions
- API mode that returns 429 with `Retry-After: 1`.
- Assert script waits appropriately and eventually succeeds.

## 12) Make instruction-to-test coverage tighter (quality + difficulty)

### Idea
Every new behavior in tests should be explicitly stated in `instruction.md` and vice versa.

### Why it increases difficulty
- Allows adding harder checks without ambiguity.
- Keeps task challenging but fair.

### Test additions
- Add explicit docstrings per behavior and maintain parity checklist.

## Recommended upgrade path

If you want to increase difficulty without making the task unwieldy, implement in this order:

1. Activity-level dedup by `event_id` (#1)
2. Multi-endpoint integration (#2)
3. Temporal filtering (#3)
4. Broader error handling (#4)
5. Stronger anti-cheating variability (#9)

This sequence preserves the original API-to-CSV spirit while making the task substantially less trivial.
