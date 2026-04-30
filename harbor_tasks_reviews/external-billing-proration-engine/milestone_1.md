You are repairing an external billing proration engine that calculates and applies prorated charges from multiple billing plans. The service validates charge inputs, stores a versioned billing ledger, returns historical operations to reconnecting clients, and can rebuild account state from stored history after a restart.

`/app/app.py` is the public entrypoint and must remain unchanged. Do not modify protected files; the verifier may compare against `/baseline_nonmutable.tgz`.

Reject boolean `amount` and `base_version` values, negative amounts, empty descriptions, and out-of-range base versions with `ValueError`. Rejected operations must not change account state or consume a sequence number.
