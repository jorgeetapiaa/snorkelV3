You are repairing an external billing proration engine that calculates and applies prorated charges from multiple billing plans. The service validates charge inputs, stores a versioned billing ledger, returns historical operations to reconnecting clients, and can rebuild account state from stored history after a restart.

The file /app/app.py is the public entrypoint and must remain unchanged. Do not modify protected files; the verifier may compare against /baseline_nonmutable.tgz.

The engine must reject any charge where the amount or base_version is a boolean, where the amount is negative, where the description is empty, or where the base_version falls below zero or above the current account version. Every rejected charge must raise a ValueError and must not mutate account state or consume a sequence number.

After every accepted charge, the account version must equal the number of stored history entries, and those entries must carry contiguous version values 1, 2, 3 and so on in ascending order. Rebuilding state from stored history must reproduce the same balance and version as the live account. The reconnect(since_seq=N) method uses an exclusive lower bound and must return only operations with seq greater than N, ordered by ascending seq. A fresh connect() call must return the full stored backlog starting at seq 1.

The first milestone covers input validation: rejecting boolean amount and base_version values, negative amounts, empty descriptions, and out-of-range base versions with ValueError, while ensuring that rejected operations do not change account state or consume a sequence number.

The second milestone covers data-integrity invariants: keeping account version and history length in sync, ensuring history versions are contiguous, making replay rebuild the same balance and version as live state, and returning ordered backlog data from connect() and reconnect().

Agents must not modify /app/app.py or other protected baseline files, must not consume sequence numbers for rejected charges, and must not return reconnect results that include operations at or below since_seq or out-of-order backlog entries.

You may modify only the following files: /app/api/charges.py, /app/api/validation.py, /app/billing/charge_notifier.py, /app/db/billing_store.py, /app/db/billing_validator.py, and /app/state/billing_rebuilder.py.
