# Diagnostics

Each diagnostic record is `{ "seq": <int>, "code": <string>,
"severity": <string>, "request_id": <string>, "detail": <string> }`.
Both `request_id` and `detail` are always present as strings; the
empty string `""` is used where the columns below specify it.

## Closed code set

This table is the single source of truth for every diagnostic record's
`severity`, `request_id`, and `detail` fields. The prose in
`events.md` describes only **when** each code fires; the per-field
values come from this table.

| Code                   | Severity | `request_id`                                  | `detail`                                          | Trigger                                                                |
|------------------------|----------|-----------------------------------------------|---------------------------------------------------|------------------------------------------------------------------------|
| `E_QUEUE_FULL`         | error    | the `checkout` event's `request_id`           | `""`                                              | `checkout` cannot enqueue because queue is full and policy forbids drop |
| `W_QUEUED`             | warn     | the `checkout` event's `request_id`           | `""`                                              | `checkout` queued instead of dispatched                                |
| `W_DROPPED_QUEUE_FULL` | warn     | the `checkout` event's `request_id`           | `""`                                              | `checkout` dropped because queue full and `drop_on_queue_full=true`    |
| `W_TTL_RECLAIMED`      | warn     | the reclaimed slot's prior `occupant_id`      | the reclaimed slot's `slot_id`, base-10 string    | A `tick` reclaimed an expired slot                                     |
| `W_QUEUED_CANCEL`      | warn     | the `checkin` event's `request_id`            | `""`                                              | `checkin` removed a still-queued request                               |
| `W_UNKNOWN_REQ_CHECKIN`| warn     | the `checkin` event's `request_id`            | `""`                                              | `checkin` for an id that is neither held nor queued                    |
| `W_RESIZE_PARTIAL`     | warn     | `""`                                          | `current_size` **after** the partial shrink, base-10 string | `pool_resize` could not fully shrink due to occupied slots             |
| `W_RESIZE_NOOP`        | warn     | `""`                                          | the event's `new_size`, base-10 string            | `pool_resize` matched the current size                                 |
| `N_DISPATCHED`         | note     | the dispatched request's `request_id`         | the assigned slot's `slot_id`, base-10 string     | A request was assigned to a slot                                       |

Numeric `detail` values are rendered as plain base-10 strings with no
leading zeros, no sign, and no whitespace (e.g. `"0"`, `"1"`, `"12"`).

`severity_rank`: `error=3`, `warn=2`, `note=1`.

## Sort order in `pool_diagnostics.json`

`(seq asc, severity_rank desc, code asc, request_id asc, detail asc)`.

The simulator only ever emits codes from this table.
