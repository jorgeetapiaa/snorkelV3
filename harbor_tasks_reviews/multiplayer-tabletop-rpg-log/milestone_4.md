You are repairing a collaborative tabletop RPG session log service. Players append short narrative actions to a shared campaign log, clients can reconnect and request missed events, and the service can rebuild campaign state by replaying committed history. The current implementation has bugs in validation, concurrent same-position inserts, persistence/version bookkeeping, backlog delivery, and stale-edit consistency. A fix that only patches one layer is not enough: live state, stored history, reconnect/backlog views, and replayed state must all agree.

Do not modify `/app/app.py`.

For navigation, the validation entrypoints live under `/app/api`, insert transformation logic lives under `/app/sync`, committed state and history storage live under `/app/db`, realtime backlog delivery lives under `/app/realtime`, and replay logic lives under `/app/state`.

After your fixes, the service must satisfy these invariants.

- Invalid edits must raise `ValueError` without changing campaign state, committed history, reconnect backlog, or sequence numbering.
- Empty text is invalid. Negative positions are invalid. Boolean values are also invalid anywhere a numeric `pos` or `base_version` is required, even though Python treats `bool` as an `int` subclass.
- `base_version` must stay within the committed version range, and accepted commits must produce contiguous version numbers so the live campaign version is always equal to the number of committed history entries.
- Concurrent inserts at the same logical position must be transformed deterministically so all clients converge on the same final text.
- Persisted state and replayed state must match the in-memory committed state exactly.
- `fetch_history()` must return committed records in ascending sequence order. `connect()` must return the full committed backlog from the first record onward. `reconnect(since_seq=N)` must be exclusive and return only committed records with `seq > N`, also in ascending sequence order.
- Every record returned by `fetch_history()`, `connect()`, or `reconnect()` must expose exactly these fields and no extras: `seq`, `version`, `base_version`, `pos`, `transformed_pos`, and `text`.
- Reconnect/backlog views must preserve the original committed record contents exactly, and all returned records must be safe to read and mutate locally without changing the service’s stored state.
- The record returned by `submit_action()` for an accepted edit must describe the same committed operation that later appears in history and backlog views, and mutating the returned object locally must not change stored state.

Make stale-edit consistency hold across submit results, committed history, backlog views, and replayed state. When older base versions are transformed against newer committed inserts, every public view must still agree on sequence order, transformed positions, final content, and versioning, and earlier local mutations of returned records must not poison later reads or stale commits.

- For stale edits, validate the submitted `pos` against the latest live campaign content before transformation. If that submitted `pos` is valid, accept the edit and compute `transformed_pos` from deterministic transformation against newer committed history instead of rejecting the edit because the transformed slot moves later.
- `transformed_pos` is derived state, not a second user input. Do not apply a separate out-of-bounds rejection to the transformed value after a valid stale submission has already been accepted for transformation.
