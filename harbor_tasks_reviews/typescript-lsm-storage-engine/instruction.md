Build a Log-Structured Merge-Tree key-value storage engine exposed as an HTTP API on port 3000. The engine maintains an in-memory MemTable, a Write-Ahead Log for crash recovery, and on-disk SSTable files under `/tmp/lsmdb/L0/` through `/tmp/lsmdb/L3/`. Each `POST /admin/flush` writes a real SSTable file under `/tmp/lsmdb/L0/`. After a process crash (e.g., SIGKILL), every write that returned `200` before the crash MUST be recovered from the WAL on the next start so that subsequent reads return the pre-crash values. The compiled server entry point MUST be `/app/dist/index.js` (i.e., `node /app/dist/index.js` starts the server and triggers WAL replay). Snapshots provide MVCC read isolation: `GET /keys/:key?snapshot=<id>` reads at the sequence number captured when the snapshot was created.

All keys and values are UTF-8 strings. Max key length is 1024 bytes; max value length is 65536 bytes. Sequence numbers are strictly increasing positive integers starting at 1 after each reset.

---

**PUT /keys/:key** — `{"value": "<string>"}` → `200 {"ok": true, "sequence": <number>}`. Returns `400 {"error": "invalid_value"}` if `value` is absent, not a string, or an empty string `""`. Returns `400 {"error": "key_too_large"}` if key exceeds 1024 bytes. Returns `400 {"error": "value_too_large"}` if value exceeds 65536 bytes.

**GET /keys/:key** — `200 {"key": "<string>", "value": "<string>", "sequence": <number>}`. Returns `404 {"error": "key_not_found"}` for missing or deleted keys. Optional `?snapshot=<id>` reads at that snapshot's sequence; returns `404 {"error": "snapshot_not_found"}` for unknown snapshot ids.

**DELETE /keys/:key** — `200 {"ok": true, "sequence": <number>}`. Returns `404 {"error": "key_not_found"}` if the key does not exist or is already deleted.

**GET /keys** — range scan. Query params: `start` (inclusive, default empty = beginning), `end` (exclusive, default empty = end), `limit` (default 100, max 1000; a limit of 0 returns an empty list), `reverse` ("true" for descending lexicographic order), `snapshot`. Returns `200 {"entries": [{"key": "<string>", "value": "<string>", "sequence": <number>}]}`. Returns `400 {"error": "limit_too_large"}` if limit > 1000. Entries are sorted lexicographically by key (byte-level comparison). Deleted keys are excluded.

**GET /keys/prefix/:prefix** — prefix scan. Same query params as range scan (except start/end). Returns all keys with the given prefix, sorted. Returns `400 {"error": "limit_too_large"}` if limit > 1000.

**POST /snapshots** — creates a read snapshot at current sequence. Returns `200 {"id": <number>, "sequence": <number>}`. Snapshot ids are strictly increasing.

**DELETE /snapshots/:id** — releases a snapshot. Returns `200 {"ok": true}`. Returns `404 {"error": "snapshot_not_found"}` for unknown ids.

**POST /admin/compact** — runs compaction. Returns `200 {"ok": true, "files_compacted": <number>}`. The `files_compacted` count is the number of input SSTable files merged. Compaction is snapshot-aware: let `min_snapshot_seq` be the sequence captured by the oldest currently-active snapshot (or `0` if no snapshots are active). For every user key, every entry — including older value versions and tombstones — whose sequence is `>= min_snapshot_seq` MUST be preserved by compaction so that any read at any active snapshot returns the same key/value/sequence it would have returned before compaction. Older entries (seq `< min_snapshot_seq`) may be dropped, and when no snapshots are active only the newest entry (or tombstone) per key needs to be retained.

**POST /admin/flush** — flushes the current MemTable to an L0 SSTable. Returns `200 {"ok": true}`. Flushing an empty MemTable is a no-op (does not create a file).

**POST /admin/reset** — clears all data, all SSTables, WAL, and all snapshots. Resets sequence numbers to 0 (next write gets sequence 1). Returns `200 {"ok": true}`.

**GET /stats** — returns `200` with:
- `memtable_entries`: current MemTable entry count
- `memtable_size_bytes`: approximate MemTable size in bytes
- `l0_files`: number of L0 SSTable files
- `l1_files`: number of L1 SSTable files
- `l2_files`: number of L2 SSTable files
- `bloom_queries`: total bloom filter queries across all SSTables
- `bloom_hits`: total bloom filter positive responses (true or false positives)
- `total_writes`: total PUT operations since last reset
- `total_reads`: total GET key lookups since last reset
- `compactions_run`: total compaction runs since last reset

All fields are non-negative integers. `bloom_hits` is always <= `bloom_queries`.
