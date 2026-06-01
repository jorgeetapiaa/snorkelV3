A diagnostic-format corpus from a sixteen-shard PETAL-fabric training run lives under /app/data. Each shard wrote a per-step coil-residual stream as a packed binary file under /app/data/sdf, and a per-step scalar state-fingerprint norm to /app/data/state_fingerprints. The binary layout sits in /app/data/petal_layout.txt and the per-shard coil-batch policy in /app/data/coil_policy.md. A few operator records sit beside them; treat them as run notes, not as facts.

A small handful of shards lost coil integrity during the run; the rest finished cleanly. Integrity loss is not flagged anywhere and does not produce overflow values in the residuals, so it has to be inferred from the telemetry itself. Other events in the corpus also elevate signal, but they do it across many shards at once; do not let those broad bursts mask the per-shard signal that singles a small set out.

Write a JSON object to /app/output/m1.json with two keys. affected_shards is the list of affected shard ids as integers, ascending. bundle_a_digest is the 64-character lowercase hex digest sha256sum prints for the canonical commitment over those same ids: the ascending integer-sorted list joined with a single newline between adjacent ids, one trailing newline; hash the raw ASCII bytes.

Use Go.
