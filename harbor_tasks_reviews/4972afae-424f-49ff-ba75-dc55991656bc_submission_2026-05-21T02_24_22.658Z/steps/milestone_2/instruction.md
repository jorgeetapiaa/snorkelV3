Narrow the affected shards to the per-step intervals where integrity was lost. Read affected_shards from /app/output/m1.json; do not re-detect. Each affected shard has one or two intervals; contiguous runs are one interval and close runs on the same shard merge.

An interval is a co-elevation window where the same two kernel streams sit jointly above their per-stream noise floor while the others stay near theirs. Aggregate norms across all streams will not localize this; per-stream baselines do. Run-level contention also co-elevates streams but across many at once; exclude those bursts.

The state-fingerprint norm responds to integrity loss after a variable downstream lag of tens to a few hundred steps, so it cannot locate the interval. Use it only as a confirmation gate: candidates whose post-interval norm rises sustainedly above their pre-interval baseline at any tested offset are real; the rest are noise.

Write /app/output/m2.json with one key shard_intervals, a list of objects with integer keys shard_id, start_step, end_step, sorted ascending by shard_id then start_step. end_step is inclusive. The next step hashes start_step and end_step from this file verbatim against a canonical commitment, so both endpoints are checked exactly.

Use Go.
