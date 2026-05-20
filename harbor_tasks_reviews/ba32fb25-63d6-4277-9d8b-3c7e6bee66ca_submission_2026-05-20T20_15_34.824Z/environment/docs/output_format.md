# Output format

Write exactly four files under `/app/output/`. Every file is canonical
JSON: UTF-8 ASCII, two-space indent, lex-sorted keys, no extra keys
beyond the documented set, single trailing `\n`. Reruns on identical
inputs are byte-identical.

## `pool_state.json`

```
{
  "name": "<pool name>",
  "current_size": <int>,
  "now_ticks_final": <int>,
  "slots": [
    {"slot_id": <int>, "occupant_id": <string|null>, "expires_at": <int|null>}
  ],
  "queue": [
    {"request_id": <string>, "ttl_ticks": <int>, "enqueued_seq": <int>}
  ]
}
```

Slots are sorted by `slot_id` ascending. The queue is in FIFO order
(head first).

## `dispatches.json`

```
{
  "dispatches": [
    {"seq": <int>, "request_id": <string>, "slot_id": <int>, "expires_at": <int>}
  ]
}
```

Sorted by `(seq, slot_id)`. When `policy.track_dispatches=false`,
exactly `{"dispatches": []}`.

## `pool_diagnostics.json`

```
{ "diagnostics": [ ... see diagnostics.md ... ] }
```

## `summary.json`

```
{
  "current_size_final": <int>,
  "dispatches_total": <int>,         # always counts dispatches even if track_dispatches=false
  "events_total": <int>,
  "max_seq": <int|null>,             # null only when no events
  "now_ticks_final": <int>,
  "queue_length_final": <int>,
  "reclaimed_total": <int>,          # number of W_TTL_RECLAIMED events
  "slots_idle_final": <int>,
  "slots_occupied_final": <int>
}
```
