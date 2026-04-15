You are repairing a collaborative tabletop RPG session log service. Players add short actions to a shared campaign log while other clients stay connected or reconnect later to catch up. Right now the service has a cluster of bugs that show up in different layers at once: some bad edits are accepted when they should be rejected, inserts at the same position do not always settle in one stable order, reconnect clients can see the wrong backlog, and replaying stored history can drift from the live campaign state.

Do not modify `/app/app.py`.

The important challenge is to make the whole system agree. A rejected edit must leave the campaign exactly as it was. Accepted edits must produce one committed history that lines up with the live campaign text, reconnect snapshots, and replayed state. When two players insert at the same place or a player submits an edit based on an older version, the service still needs to converge on one stable result. Returned history and backlog records should describe the committed operation consistently and should be safe for callers to inspect or even mutate locally without changing stored state.

For navigation, validation entrypoints live under `/app/api`, insert transformation logic lives under `/app/sync`, committed state and history storage live under `/app/db`, realtime backlog delivery lives under `/app/realtime`, and replay logic lives under `/app/state`.

Global requirements that apply throughout the task:

- Invalid edits must raise `ValueError` without changing campaign state, committed history, reconnect backlog, or sequence numbering.
- Empty text is invalid.
- Negative positions are invalid.
- Boolean values are invalid anywhere a numeric `pos` or `base_version` is expected, even though Python treats `bool` as an `int` subclass.
- `pos` must be validated against the latest live campaign content at the moment the edit is checked, even for stale edits whose `base_version` is older than the current version. If `pos` is within the current live content bounds, the edit may still be accepted and later transformed against newer committed history.
- `transformed_pos` is derived from that valid submitted `pos` by deterministic transformation against newer committed history; callers should not treat it as a second user input that is independently rejected for being beyond the pre-transform live length.
- `base_version` must stay within the committed version range.
- Accepted commits must produce contiguous version numbers so the live campaign version is always equal to the number of committed history entries.
- Concurrent inserts at the same logical position must resolve in one deterministic order.
- Persisted state and replayed state must match the in-memory committed state exactly.
- `fetch_history()` must return committed records in ascending sequence order.
- `connect()` must return the full committed backlog from the first record onward.
- `reconnect(since_seq=N)` must be exclusive and return only committed records with `seq > N`, also in ascending sequence order.
- Every record returned by `fetch_history()`, `connect()`, or `reconnect()` must expose exactly these fields and no extras: `seq`, `version`, `base_version`, `pos`, `transformed_pos`, and `text`.
- Reconnect and backlog views must preserve the original committed record contents exactly, and all returned records must be detached snapshots that callers can mutate locally without changing stored state.
- The record returned by `submit_action()` for an accepted edit must describe the same committed operation that later appears in history and backlog views, and mutating the returned object locally must not change stored state.

## Milestone 1
Fix input handling and same-position insert behavior. Bad edits should fail cleanly without mutating the campaign, and concurrent inserts at the same logical position should resolve in one deterministic order.

## Milestone 2
Fix commit bookkeeping, reconnect delivery, and replay consistency. Accepted edits should advance the campaign in a clean committed sequence, reconnect clients should receive the right ordered backlog, and replay should rebuild the same campaign state as the live system.

## Milestone 3
Fix the public record-returning paths so they all expose the same committed information and behave like detached snapshots. History reads, backlog reads, and accepted submit results should agree with one another, and changing a returned object locally must not corrupt stored state.

## Milestone 4
Fix stale-edit behavior so older client submissions still reconcile consistently with newer committed inserts. Submit results, stored history, reconnect views, and replayed state must continue to agree even after those stale edits are transformed against newer history.
