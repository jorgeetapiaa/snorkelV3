# cpp-dapr-component-arbiter — Normative Specification

This document is the binding contract. Wherever instruction.md and SPEC.md
disagree, SPEC.md wins. All semantics below are deterministic.

## 1. Input layout

- `policy.json` — global tunables.
- `components/*.component.json` — one file per component record.
- `subscriptions/*.subscription.json` — one file per subscription-tier rule.
- `apps/*.app.json` — one file per app descriptor.

Discovery: read every file with the four extensions above under the
input directory (no recursion into other extensions). The reader
must accept the files in any filesystem order — all subsequent
processing iterates the parsed records in a deterministic order
specified per output below.

### 1.1 `policy.json`

- `invoke_horizon` (int, >0): component invocation is enumerated
  over the inclusive tick window `[0, invoke_horizon)`.
- `retry_window` (int, 0 < x ≤ invoke_horizon): the prefix
  `[0, retry_window)` is the retry window.
- `subscription_scope_order` (list of 3 distinct strings drawn from
  `{"app","realm","route"}`): the subscription precedence
  stack, HIGHEST-FIRST. The first element wins on overlap. The
  order is NOT lexicographic.
- `retry_pin_threshold` (int, ≥0): a component is eligible to be
  retry-pinned only if `retry_budget >= retry_pin_threshold`.

### 1.2 `<component>.component.json`

- `id` (string, unique across all components).
- `topic_class` (string, may repeat across components).
- `kind` (string ∈ {"component","draft"}).
- `retry_budget` (int, ≥0).
- `enable_ticks` (list of int ticks, each in
  `[0, invoke_horizon)`).
- `app_id` (string).
- `depends_components` (list of strings; each entry SHOULD be a component id).
- `broadcasts_topics` (list of strings; each entry is a
  `topic_class`, not an id).
- `failing` (bool).

### 1.3 `<subscription>.subscription.json`

- `id` (string, unique across all subscriptions).
- `tier` (string ∈ {"app","realm","route"}).
- `applies_to` (string): for `tier="app"` this is an
  app id; for `tier="realm"` this is an app
  `realm`; for `tier="route"` this is a component `topic_class`.
- `block_windows` (list of `[start,end)` tick pairs, half-open,
  sorted by `start` ascending in input).

### 1.4 `<app>.app.json`

- `id` (string, unique across all apps).
- `realm` (string).
- `tags` (list of strings).

## 2. App resolution (twist 1 — aliasing)

For a component R with `app_id = i`:

- The APP subscription set for R = subscriptions G with
  `tier="app"` and `applies_to == i`.
- The REALM subscription set for R = subscriptions G with
  `tier="realm"` and `applies_to == I.realm`, where `I` is the
  app whose `id == i`.
- The ROUTE subscription set for R = subscriptions G with
  `tier="route"` and `applies_to == R.topic_class`.

If no app has `id == i`, R emits a `kind="unknown_app"`
anomaly (source = `R.id`, target = `i`, detail =
`"app descriptor not found"`). The APP and REALM subscription sets
for R are then empty; the ROUTE subscription set is still computed
normally.

## 3. Three-tier subscription stack (twist 2 — non-obvious precedence)

For each non-draft component R and each candidate enable tick
`m ∈ R.enable_ticks`:

1. Compute the union of blocked ranges across all subscriptions that
   apply to R in the APP, REALM, and ROUTE sets defined above.
2. If `m` is contained in `[start,end)` of at least one blocked
   range, `m` is SUPPRESSED. Otherwise `m` is EMITTED with origin
   `"enabled"`.
3. For SUPPRESSED ticks, the WINNING tier is the first tier in
   `policy.subscription_scope_order` whose subscription set for R
   contains `m`. The WINNING subscription within that tier is the
   lexicographically smallest subscription `id` whose
   block_windows contain `m`. The pair
   `{component_id, subscription_id, tick, tier}` is appended to
   `subscription_overrides`.

## 4. Draft passivity (twist 3 — transparent boundary)

A component with `kind == "draft"`:

- Appears in `component_inventory` with all metadata.
- Receives ZERO entries in `invoke_schedule`, regardless of
  its `enable_ticks` list and regardless of any broadcast
  that targets it.
- Receives ZERO entries in `subscription_overrides`, regardless of
  any subscription that would block its ticks (its ticks are
  never evaluated).
- IS a valid `depends_components` target — other components may
  declare it.
- IS a valid broadcast target — broadcasts still pass
  through it.

## 5. Two graphs (twist 4)

### 5.1 Depends graph (used for cycles and missing-depends anomalies)

Directed edge `R -> U` whenever `U ∈ R.depends_components`. Nodes
are component ids.

- If `U` is not in `component_inventory`, emit an anomaly
  `{detail: "depends component not found", kind: "missing_depends_component", source: R.id, target: U}`.
- `component_cycles` lists non-trivial strongly connected components
  (size ≥ 2 or a singleton with a self-loop). Each cycle is
  reported as a sorted list of component ids. The outer list is
  sorted by `cycle[0]` ascending.

### 5.2 Broadcast graph (used for topic broadcast and broadcast taint)

Directed edge `R -> K` whenever there exists a topic
`g ∈ R.broadcasts_topics` with `K.topic_class == g`. Multiple K
may match a single topic g — all such edges exist.

- If `R.broadcasts_topics` contains a topic `g` such that no
  component has `topic_class == g`, emit
  `{detail: "no component claims this topic", kind: "missing_broadcast_topic", source: R.id, target: g}`.

### 5.3 Broadcast propagation and `broadcast_trace`

For each `enabled`-origin emission `(R, m)`:

For each `g ∈ R.broadcasts_topics` that resolves to at least one
component, and for each component K with `K.topic_class == g`:

- Let `m' = min(m + 1, invoke_horizon - 1)`.
- Append to `broadcast_trace` an entry
  `{source_component: R.id, target_component: K.id, tick: m'}`.
- If K is DRAFT: still broadcast K's `broadcasts_topics`
  transitively at `m'' = min(m' + 1, invoke_horizon - 1)`, but
  emit no `invoke_schedule` entry for K itself.
- If K is NON-DRAFT: emit an `invoke_schedule` entry
  `{component_id: K.id, origin: "delegated", tick: m'}` only if K
  does not already have an entry at `(tick = m')`. Continue the
  broadcast from K at tick `m''` regardless of dedup.
- Broadcasts terminate when revisiting a `(component, tick)` pair
  already enqueued in this BFS layer. The broadcast is
  breadth-first and starts fresh for each enabled-origin
  seed.

## 6. Reverse propagation (twist 5 — failing audit)

Initialize taint reasons per component as the empty set.

- For each component Q with `failing == true`, add reason
  `"self_failing"` to Q.
- For each component Q with `failing == true`, walk the DEPENDS
  graph in REVERSE (predecessors) transitively from Q. Every
  visited component (excluding Q itself) gains reason
  `"requires_failing"`.
- For each component Q with `failing == true`, walk the BROADCAST
  graph FORWARD (successors) transitively from Q. Every visited
  component (excluding Q itself) gains reason
  `"downstream_of_failing"`.

The output `failing_audit` lists every component in inventory
exactly once with `tainted = (reasons != [])`, `reasons` sorted
lexicographically and deduplicated.

## 7. Retry pin (twist 6 — cross-cutting override)

A `seed` is a non-draft component R where:

- `R.retry_budget >= policy.retry_pin_threshold`, AND
- at least one tick in `R.enable_ticks` lies in
  `[0, retry_window)`.

For each seed R, compute `cluster(R)` = `{R}` ∪ all components
reachable in the BROADCAST graph from R regardless
of retry_budget. The cluster is emitted in `retry_pin_clusters` as
`{cluster: sorted(cluster(R)), seed_component: R.id}`.

For each component X that is in some `cluster(R)` AND has
`X.retry_budget >= retry_pin_threshold` AND is non-draft, append
an invoke-schedule entry
`{component_id: X.id, origin: "retry_pin", tick: 0}` if and only if
no invoke-schedule entry already exists with
`(component_id == X.id, tick == 0)`.

Retry-pin entries do NOT themselves seed new broadcasts —
they only add the tick-0 entry.

## 8. Output schema (exactly 8 top-level keys, lexicographically sorted)

All lists are sorted as specified. All object keys at every
depth are emitted in lexicographic order. The document is UTF-8
ASCII-only, encoded with two-space indentation, NO trailing
newline.

- `app_anomalies` — list of
  `{detail, kind, source, target}` where
  `kind ∈ {"missing_broadcast_topic","missing_depends_component","unknown_app"}`.
  Sort by `kind` asc, then `source` asc, then `target` asc.
- `broadcast_trace` — list of
  `{source_component, target_component, tick}` sorted by
  `source_component` asc, then `tick` asc, then
  `target_component` asc.
- `component_cycles` — list of `[id,...]`; inner lists are sorted
  by id ascending, outer list is sorted by `cycle[0]` ascending.
- `component_inventory` — list of
  `{id, app_id, kind, retry_budget, topic_class}` sorted by
  `id` ascending.
- `failing_audit` — list of `{component_id, reasons, tainted}`
  sorted by `component_id` ascending; `reasons` is sorted unique.
- `invoke_schedule` — list of `{component_id, origin, tick}` where
  `origin ∈ {"enabled","delegated","retry_pin"}`, sorted by
  `component_id` asc, then `tick` asc, then `origin` asc.
- `retry_pin_clusters` — list of
  `{cluster: [component_id,...], seed_component: id}`, sorted by
  `seed_component` ascending.
- `subscription_overrides` — list of
  `{component_id, subscription_id, tick, tier}`, sorted by
  `component_id` asc, then `tick` asc.

## 9. Canonical encoding

Serialize as a single JSON object whose top-level keys are the
eight strings above, in lexicographic order, with all nested
keys also lexicographically ordered, two-space indented, ASCII
only, with NO trailing newline. Two correct implementations
must produce byte-identical output for the same input.
