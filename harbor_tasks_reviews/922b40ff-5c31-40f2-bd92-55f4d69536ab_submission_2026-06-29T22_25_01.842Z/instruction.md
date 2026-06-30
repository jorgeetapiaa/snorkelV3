Inode quota reconciliation passes look healthy after a subtree move, but paired replay lanes still disagree on closure and inode fields while the summary can look mostly fine.

Repair the Rust sources under `/app` so a release build of `quotactl` writes `/app/output/quota_report.json`. Lane ids are listed in `/app/docs/lane_ids.txt`. Source fixes must repair the workspace crates that implement the quota reconcile sweep; output-only edits are not sufficient.

Each row records scenario_id, quota_ok, tree_ok, migrate_ok, drift_code, and inode_hex (exactly 16 lowercase hexadecimal digits). The summary records rows_total, quota_status, tier_span, and trace_digest. Mirror pairs are subtree_base with subtree_base_echo, migrate_vacuum with migrate_vacuum_echo, and rollback_lane with rollback_lane_echo. Coherent runs keep drift_code at 0 on every row, all three closure booleans true, matching inode_hex on each pair, and quota_status reading balanced.

The sweep must satisfy these quota semantics across the workspace crates that feed the driver:

- Quota cache storage must refresh when the fragment stamp advances without a step rollover. Reusing prior storage in that case leaves quota_ok false.
- Inode fold must incorporate the step index together with the current family index and the previous family index. A stamp derived from the step index alone is not sufficient for tree monotonicity.
- Migrate gate ordering must record the side-effect hook before the gate flag so every step leaves migrate_ok true under the shipped lane table.
- Epoch words in `/app/data/epoch_words.bin` are stored big-endian; the catalog reader must decode them accordingly so tree_ok agrees with the ladder-derived epoch for each scenario.
- Inode-byte rolling sum over the sixteen-character inode_hex encoding must include every byte; omitting the final byte leaves quota_ok false.

The module comment above `/app/m2/k81/src/main.rs` defines tier_span and trace_digest. Rebuild with `cargo build --release --locked` from `/app` and rerun `/app/target/release/quotactl` to regenerate the report. Hand-written JSON will not pass verification; the normal pipeline must emit `/app/output/quota_report.json`.
