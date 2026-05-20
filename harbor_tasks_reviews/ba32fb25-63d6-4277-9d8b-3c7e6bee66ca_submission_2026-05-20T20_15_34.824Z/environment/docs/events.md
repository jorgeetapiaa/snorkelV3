# Event semantics

All events are records `{ "seq": <int>, "type": <string>, ... }`.
`seq` must be dense from `0`. Unknown event types and extra/missing
fields are malformed.

## `checkout`

Fields: `seq`, `type="checkout"`, `request_id`, `ttl_ticks`.

* `request_id` matches `^[A-Za-z0-9._-]{1,32}$`. Reusing an id while it
  is still checked out or queued is malformed.
* `ttl_ticks` is in `[1, 100000]`.
* If any slot is idle, pick the smallest idle `slot_id`. Mark it
  occupied with `expires_at = now_ticks + ttl_ticks`. Append a
  dispatch record `{seq, request_id, slot_id, expires_at}`. Emit
  `N_DISPATCHED` (see `diagnostics.md` for its `request_id` /
  `detail` payload — applies to every diagnostic in this file).
* Otherwise, if `len(queue) < policy.max_queue_depth`, append the
  request to the tail of the queue (`{request_id, ttl_ticks,
  enqueued_seq}`) and emit `W_QUEUED`.
* Otherwise, if `policy.drop_on_queue_full=true`, emit
  `W_DROPPED_QUEUE_FULL` and discard. If `false`, emit
  `E_QUEUE_FULL`.

## `checkin`

Fields: `seq`, `type="checkin"`, `request_id`.

* If a slot currently holds `request_id`, free it (clear occupant and
  `expires_at`). Then drain one waiter (FIFO): if the queue is
  non-empty, take its head, assign it to the just-freed slot with
  `expires_at = now_ticks + ttl_ticks`, append a dispatch record, and
  emit `N_DISPATCHED`.
* If no slot holds the request and the request is in the queue,
  remove it and emit `W_QUEUED_CANCEL`.
* Otherwise emit `W_UNKNOWN_REQ_CHECKIN` and do nothing else.

## `tick`

Fields: `seq`, `type="tick"`. Increment `now_ticks` by `1`. Then in
ascending `slot_id` order, free every slot whose
`expires_at <= now_ticks`, emitting `W_TTL_RECLAIMED`. After all
reclaims, drain the queue: while there are both idle slots and
waiters, pop the FIFO head and assign it to the smallest idle slot
id; emit `N_DISPATCHED` for each assignment. Every waiter dispatched
in this drain step gets `expires_at = now_ticks + waiter's stored
ttl_ticks` (i.e. the post-increment `now_ticks` plus the original
`ttl_ticks` the waiter was enqueued with), an appended dispatch
record `{seq, request_id, slot_id, expires_at}`, and the dispatch
record's / `N_DISPATCHED`'s `seq` is the tick event's `seq`, not the
original checkout's.

## `pool_resize`

Fields: `seq`, `type="pool_resize"`, `new_size` ∈ `[1, 1024]`.

* Growing (`new_size > current_size`): append slots at ids
  `current_size .. new_size-1`, all idle. After growth, drain the
  queue as in `tick`. Drain dispatches use the `pool_resize` event's
  `seq` and `expires_at = now_ticks + waiter's stored ttl_ticks`;
  `now_ticks` is **not** advanced by `pool_resize`.
* Shrinking (`new_size < current_size`): repeatedly remove the
  highest-numbered slot **only when it is idle**. If the top slot is
  occupied, stop. Slot ids therefore remain dense
  `0..current_size-1`. After shrink, if `current_size != new_size`
  emit `W_RESIZE_PARTIAL`.
* If `new_size == current_size`, emit `W_RESIZE_NOOP`.
