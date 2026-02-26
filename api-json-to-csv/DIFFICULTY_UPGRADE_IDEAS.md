# API-JSON-to-CSV: Difficulty Upgrade Ideas

This document outlines possible changes to increase task difficulty so agents have a harder time solving it. Each idea includes impact on **task** (instruction), **solution**, **tests**, and **data** (api_server.py).

---

## 1. Pagination (API returns multiple pages)

**Difficulty:** Medium–High

**Idea:** The API returns paginated results. The agent must fetch all pages (e.g., `GET /api/activities?page=1`, `page=2`, …) and merge them before filtering and aggregating.

**Task changes:**
- Document pagination: `page` query param, `total_pages` in response, or `next_page` URL
- Require fetching all pages before processing

**Solution changes:**
- Loop over pages until no more data
- Merge users from all pages (handle duplicate user IDs if same user appears across pages)

**Tests changes:**
- Add tests for multi-page fetch (e.g., 3+ pages)
- Verify all users from all pages are included
- Anti-cheating: verify multiple API calls made (not just one)

**Data changes:**
- Split `USER_ACTIVITY_DATA` across multiple pages in api_server.py
- Add pagination metadata to response

---

## 2. Activity type breakdown (columns per type)

**Difficulty:** Medium

**Idea:** Instead of a single `activity_count`, require columns for each activity type: `login_count`, `page_view_count`, `download_count`, `logout_count`. Agents must parse activity `type` and aggregate per type.

**Task changes:**
- Update CSV schema: `user_id`, `user_name`, `login_count`, `page_view_count`, `download_count`, `logout_count`
- Specify exact column order and that missing types = 0

**Solution changes:**
- Use `collections.Counter` or dict to count by type per user
- Handle activity types not in schema (ignore or document)

**Tests changes:**
- Assert correct counts per type for each user
- Add users with 0 for some types
- Verify column order

**Data changes:**
- Add more activity types (e.g., `upload`, `share`)
- Add users with sparse activity types (zeros for some)

---

## 3. Date-range filtering

**Difficulty:** Medium

**Idea:** Only include activities within a date range (e.g., last 7 days, or configurable via env var). `activity_count` is the count of activities *within* that range, not total.

**Task changes:**
- Document date filtering: e.g., "Only count activities where timestamp is within the last 7 days (from a reference date, or use current date)"
- Add `REFERENCE_DATE` or `DAYS_BACK` env var

**Solution changes:**
- Parse ISO timestamps, filter by date, then aggregate
- Use `datetime` for comparisons

**Tests changes:**
- Test with different date ranges
- Include users whose activities fall partly inside/outside range
- Verify users with 0 in-range activities are excluded or have activity_count=0

**Data changes:**
- Add timestamps spanning multiple days (some old, some recent)
- Add users with only old activities (should get 0 or be excluded)

---

## 4. Multiple endpoints (users + activities separate)

**Difficulty:** High

**Idea:** Users and activities come from different endpoints: `GET /api/users` (id, name, active) and `GET /api/activities?user_id=X` (or a bulk endpoint). Agent must join them.

**Task changes:**
- Document two endpoints and the join logic
- Specify how to fetch activities per user (or bulk with user_id filter)

**Solution changes:**
- Fetch users first, filter active, then fetch activities per user (or in bulk)
- Join and aggregate

**Tests changes:**
- Verify both endpoints are called
- Anti-cheating: stats per endpoint
- Test with users who have no activities (activity_count=0)

**Data changes:**
- Split api_server.py into `/api/users` and `/api/activities` (or `/api/activities/<user_id>`)
- Add users with no activities

---

## 5. Sorting and output order

**Difficulty:** Low–Medium

**Idea:** Require output sorted by `activity_count` descending, then by `user_name` ascending for ties. Document this explicitly.

**Task changes:**
- Add: "Rows must be sorted by activity_count descending; for ties, by user_name ascending."

**Solution changes:**
- Sort rows before writing: `sorted(rows, key=lambda r: (-r['activity_count'], r['user_name']))`

**Tests changes:**
- Assert row order matches sort criteria
- Add multiple users with same activity_count to test tie-breaking

**Data changes:**
- Ensure at least two users have the same activity_count (e.g., 6)

---

## 6. Authentication (API key or Bearer token)

**Difficulty:** Medium

**Idea:** API requires an API key in header or query. Key is provided via env var `API_KEY`. Requests without it return 401.

**Task changes:**
- Document `API_KEY` env var and header format (e.g., `X-API-Key: {API_KEY}`)
- Note that 401 means missing/invalid key

**Solution changes:**
- Read `API_KEY` from env, add to request headers
- Handle 401 with clear error

**Tests changes:**
- Run with `API_KEY` set; verify requests succeed
- Optionally: run without key, expect script to fail with clear message
- Anti-cheating: verify key is used (server checks header)

**Data changes:**
- api_server.py checks for `X-API-Key` header, returns 401 if missing

---

## 7. Randomized / dynamic data

**Difficulty:** Medium (anti-cheating)

**Idea:** API returns different data each run (e.g., random user IDs, names, activity counts). Hardcoding expected output fails.

**Task changes:**
- No schema change; instruction stays the same

**Solution changes:**
- Solution must be generic (no hardcoded user IDs or counts)

**Tests changes:**
- Tests fetch from API to get expected data, then compare script output to that
- No hardcoded `EXPECTED_ACTIVE_USERS`; derive from API response

**Data changes:**
- api_server.py generates random users/activities on startup (with fixed seed for reproducibility within a run)
- Or: multiple static datasets, server picks one based on env var

---

## 8. Exclude certain activity types from count

**Difficulty:** Low–Medium

**Idea:** `activity_count` excludes specific types (e.g., `logout`). Document: "Count only login, page_view, download; exclude logout."

**Task changes:**
- Document which types to include/exclude in the count

**Solution changes:**
- Filter activities by type before counting: `len([a for a in activities if a['type'] not in EXCLUDED])`

**Tests changes:**
- Verify logout (and other excluded types) are not counted
- Add users with only excluded activities (activity_count=0)

**Data changes:**
- Ensure mix of included and excluded types
- Add user with only `logout` activities

---

## 9. Nested or irregular JSON structure

**Difficulty:** Medium–High

**Idea:** Response structure is less flat: e.g., `data.records` instead of `users`, or activities nested under `user.events.items` with different key names.

**Task changes:**
- Update response schema in instruction to reflect actual structure
- Use non-obvious keys (e.g., `usr_id`, `display_name`, `is_active`)

**Solution changes:**
- Navigate nested structure correctly
- Map non-standard keys to CSV columns

**Tests changes:**
- Assert correct extraction from nested paths
- Test with optional/missing nested fields

**Data changes:**
- Restructure api_server.py response (e.g., `{"data": {"records": [...]}}`)
- Use different key names than in current schema

---

## 10. Retry logic and rate limiting

**Difficulty:** Medium

**Idea:** API may return 429 (rate limit) or 503 (temporary failure). Agent must implement retries with backoff.

**Task changes:**
- Document that transient errors may occur; script should retry with exponential backoff
- Specify max retries (e.g., 3)

**Solution changes:**
- Wrap requests in retry loop (e.g., `tenacity` or manual loop)
- Respect Retry-After if present

**Tests changes:**
- Mock or configure server to return 429/503 on first N requests, then 200
- Verify script eventually succeeds
- Verify retries occurred (e.g., via __stats)

**Data changes:**
- api_server.py: optional mode that returns 429 for first 1–2 requests

---

## 11. Combined: Pagination + activity type breakdown + sorting

**Difficulty:** High

**Idea:** Combine multiple upgrades for a significantly harder task: paginated API, per-type counts, and sorted output.

**Task/Solution/Tests/Data:** Apply changes from ideas 1, 2, and 5 together.

---

## 12. UTF-8 and special characters

**Difficulty:** Low

**Idea:** Add user names with Unicode (emojis, accents, non-Latin scripts). Ensure CSV is UTF-8 and round-trips correctly.

**Task changes:**
- Explicitly require UTF-8 encoding for the CSV
- Mention that names may contain Unicode

**Solution changes:**
- Use `encoding="utf-8"` when opening the file

**Tests changes:**
- Add user with Unicode name (e.g., "José García", "田中太郎", "Test 😀")
- Verify round-trip

**Data changes:**
- Add users with Unicode names in api_server.py

---

## 13. Multi-source API with unit normalization and conversion report (inspired by mixed-json-csv)

**Difficulty:** Hard

**Idea:** Inspired by the `tasks/mixed-json-csv` task. The API returns user activity data where numeric fields (e.g., `session_duration`, `data_transferred`, `last_active`) contain values with units (e.g., `"45 min"`, `"2.5 GB"`, `"72F"`). The agent must: (1) fetch from multiple endpoints or paginated responses, (2) detect and normalize units to SI or canonical form, (3) handle localized number formats (comma decimals, thousands separators), (4) merge data from different sources with varying schemas, (5) produce both a CSV output and a JSON normalization report documenting all conversions and assumptions.

**Task changes:**
- Document multiple data sources: e.g., `GET /api/activities` (main) and `GET /api/user_metadata` (supplementary), or paginated endpoints
- Add schema for values with units: `session_duration` ("45 min", "1.5 h"), `data_transferred` ("2.5 GB", "512 MB"), `last_active_temp` ("72F", "21°C") — agent must detect and convert
- Require two outputs: `/app/output/user_activity.csv` (normalized CSV) and `/app/normalization_report.json` (conversion documentation)
- Specify conversion formulas (e.g., min→seconds, GB→bytes, F→K)
- Document "first unit encountered" rule for mixed units across sources
- Require timestamp normalization to ISO 8601 UTC
- Handle missing fields (null/NaN) when merging schemas from different sources

**Solution changes:**
- Implement unit detection (regex for suffixes: min, h, GB, MB, F, °C, etc.)
- Implement numeric normalization (strip units, handle comma decimals, thousands separators)
- Apply conversion formulas per field
- Merge data from multiple API responses with schema alignment
- Write CSV with normalized values
- Generate JSON report: `per_field_conversions`, `unit_assumptions`, `imputations`, `drops`
- Ensure Python native types (no numpy) and string timestamps

**Tests changes:**
- Verify both output files exist and are valid
- Assert unit conversions are correct (e.g., "45 min" → 2700, "72F" → ~295.37K)
- Verify normalization report has required structure and documents conversions
- Test localized number formats ("24,6 min" → 24.6)
- Verify schema merging (missing fields = null)
- Anti-cheating: verify API was called (stats endpoint)
- Verify "first unit encountered" is documented when same field has different units across sources

**Data changes:**
- api_server.py: Add second endpoint (e.g., `/api/user_metadata`) or paginate with different unit mixes
- Include values with units: "45 min", "2.5 GB", "72F", "21.1 °C", "24,6 min"
- Add thousands separators: "1 234.5 min", "2,567.8 MB"
- Vary schema per source: some have `session_duration`, others have `data_transferred`; merge with NaN for missing
- Add timestamps in different formats (ISO, date-only, with timezone) requiring normalization

---

## Recommended starting point

For a meaningful difficulty bump without a full redesign:

1. **Pagination (idea 1)** – Forces multi-request logic and merging.
2. **Activity type breakdown (idea 2)** – Requires parsing and per-type aggregation.
3. **Sorting (idea 5)** – Simple but easy to miss; tests catch it.

Combining 1 + 2 + 5 would make the task substantially harder while staying within the same general "API → CSV" paradigm.

For a **hard** difficulty level (inspired by mixed-json-csv): **Idea 13** combines multi-source API fetching, unit detection/conversion, localized number parsing, schema merging, and a dual-output requirement (CSV + JSON report). This mirrors the complexity of the mixed-json-csv task while keeping the API-based workflow.
