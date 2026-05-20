# Resource Pool Checkout Replay — Overview

You are simulating a fixed-size resource pool (e.g., a database
connection pool) with a FIFO waiter queue and TTL-based reclaim of
leaked checkouts. Inputs:

* `/app/data/pool.json` — pool configuration.
* `/app/data/events.json` — dense `seq` event stream.
* `/app/data/policy.json` — knobs.

Outputs in `/app/output/`:

* `pool_state.json` — final per-slot occupancy and waiter queue.
* `dispatches.json` — every (request, slot) assignment in chronological
  order; empty when `track_dispatches=false`.
* `pool_diagnostics.json` — sparse diagnostics (warns/notes/errors).
* `summary.json` — counters.

## Pool configuration (`pool.json`)

* `name` — string, `[A-Za-z0-9._-]{1,32}`.
* `initial_size` — integer in `[1, 1024]`.

## Slots and waiters

Slot ids start at `0` and run densely up to `current_size - 1`. A slot
is either idle (no occupant) or holds exactly one checked-out request
together with its `expires_at` deadline (in ticks). The waiter queue is
a strict FIFO ordered by event `seq`.

`now_ticks` starts at `0` and advances by `1` for each `tick`.
Resource ids are strings matching `^[A-Za-z0-9._-]{1,32}$`.

## Event execution rules

Events are processed in `seq` order (dense from `0`). Each event must
strictly conform to the schemas in `/app/schemas/`. Anything else
(non-dense `seq`, unknown `type`, extra/missing fields, malformed
`policy.json`/`pool.json`) terminates the simulator non-zero.

The full per-event behavior is in `events.md`.
