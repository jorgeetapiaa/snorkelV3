# Shard‑Conduit Combat Weaver — World Spec

This task describes a single twelve‑turn shard duel between one conduit wielder
and a practice construct. The duel is fully described by three immutable logs in
`/app` and three observable artefacts that also live in `/app`.

## Arena logs (read‑only)

The world exposes three fixed combat logs whose bytes never change:

- `/app/shard_combat_log.txt` — main combat log.
- `/app/shard_shadow_log.txt` — shadow barrier/instability log.
- `/app/shard_stability_log.txt` — instability trace log.

The exact contents of these files define all numeric constraints for this duel.

### Main combat log

`shard_combat_log.txt` contains exactly twelve blocks of four lines:

1. `Turn N` with `N` in `1..12`.
2. A start‑of‑turn status line in one of three forms:

   - `Status: HP H/40, Shards S, Barrier B, Instability I`
   - `Status: HP H/40, Shards S, [BARRIER/INSTABILITY CORRUPTED]`
   - `Status: [CORRUPTED]`

   Whenever `H`, `S`, `B`, or `I` appear, they equal the actual HP, Shards,
   Barrier, or Instability at the start of that turn. Corrupted fragments add no
   numeric information.

3. A narrative line that may name one of the actions `BARRIER_PULSE`,
   `SHARD_SLASH`, `SHARD_CHARGE`, or `OVERCHANNEL`, or may be corrupted. Whenever
   an action name appears, it is the action actually taken on that turn.

4. An Aftershock line in one of three forms:

   - `> Aftershock: HP now H, Shards now S, Barrier now B, Instability now I.`
   - `> Aftershock: HP now H, shard readout glitching, other metrics obscured.`
   - `> Aftershock: [METRICS CORRUPTED]`

   Any numbers in an Aftershock line equal the HP, Shards, Barrier, or
   Instability at the end of that turn. Corrupted fragments add no numeric
   information.

### Shadow log

`shard_shadow_log.txt` contains one line for each turn, in increasing turn order:

- Either `Turn N: barrier=B, instability=I`, meaning that Barrier and
  Instability at the end of turn `N` equal `B` and `I`.
- Or `Turn N: [CORRUPTED SHADOW RECORD]`, which adds no numeric information.

### Stability log

`shard_stability_log.txt` also contains one line per turn:

- Either
  `Turn N: instability_trace pre=P, post=Q, hp_start=H1, hp_end=H2`
  which gives HP and Instability at the start (`hp_start`, `pre`) and end
  (`hp_end`, `post`) of turn `N`.

- Or
  `Turn N: [NO HIGH INSTABILITY RECORDED]`, which adds no additional numeric
  constraints.

Whenever numeric fields appear in this file, they exactly match the actual duel.

## Combat state and actions

The duel revolves around four integer‑valued state variables:

- `HP` — health, with `0 < HP ≤ 40`.
- `Shards` — shard resource, with `Shards ≥ 0`.
- `Barrier` — barrier strength, with `0 ≤ Barrier ≤ 3`.
- `Instability` — overcharge meter, with `0 ≤ Instability ≤ 10`.

At the start of Turn 1 the state is:

- `HP = 40`
- `Shards = 5`
- `Barrier = 0`
- `Instability = 0`

Exactly one action occurs on each turn, chosen from the fixed set:

- `BARRIER_PULSE`
- `SHARD_SLASH`
- `SHARD_CHARGE`
- `OVERCHANNEL`

The duel lasts exactly twelve turns, so there are twelve actions in total.

## Action laws

Let the state just before an action be `(HP, Shards, Barrier, Instability)`.
Each action has world laws that relate this pre‑state to an intermediate
post‑action state on that turn.

### SHARD_SLASH

- Requires `Shards ≥ 2`.
- Shards decrease by 2.
- Base recoil removes 3 HP.
- If `Barrier > 0` before the action, Barrier decreases by 1, recoil is
  reduced by 2 HP, and Instability increases by 2.
- If `Barrier = 0` before the action, Instability increases by 1.
- HP loss from this action is the recoil after any barrier effects.

### BARRIER_PULSE

- Requires `Shards ≥ 2`.
- Shards decrease by 2.
- HP decreases by 1 from recoil.
- Barrier increases by 2 and is clamped to the range `0..3`.
- Instability decreases by 1 but never below 0.

### SHARD_CHARGE

- Shards increase by 2.
- HP does not change due to the action itself.
- If `Barrier = 0` before the action, Instability increases by 2; otherwise
  Instability increases by 1.

### OVERCHANNEL

- Requires `Shards ≥ 4`.
- Shards decrease by 4.
- Base recoil removes 4 HP and base Instability gain equals 3.
- If `Instability ≥ 6` before the action, recoil gain increases by 2 HP and
  Instability gain increases by 1.
- If `Barrier > 0` before the action, Barrier decreases by 1, recoil is
  reduced by 2 HP, and Instability gain increases by 1.
- HP loss from this action is the final recoil, and Instability increases by
  the final Instability gain.

## End‑of‑turn laws and invariants

Each turn also respects global effects that connect the post‑action state to the
end‑of‑turn state:

1. Shards regeneration: Shards increase by 1.
2. Instability bleed: whenever Instability is at least 8 at this stage, HP
   decreases by 1 from bleed.
3. Stabilisation: whenever `Barrier > 0` and `Instability > 0`, Instability
   decreases by 1.
4. Barrier decay: whenever `Barrier > 0`, Barrier decreases by 1.

After these effects, the following always hold for every turn described by the
logs:

- `HP > 0`
- `Shards ≥ 0`
- `0 ≤ Barrier ≤ 3`
- `0 ≤ Instability ≤ 10`

For each turn, HP changes that arise inside the action laws count as **action
recoil** HP loss for that turn. HP changes that arise from Instability bleed in
the global effects count as **Instability bleed** HP loss for that turn. No
other rule in this duel changes HP.

## Global consistency and uniqueness

The three logs, the initial state, the action laws, the end‑of‑turn laws, and
the invariants jointly describe a single twelve‑turn duel.

In this duel:

- All numeric data in the three logs agree with one sequence of twelve states
  and twelve actions that obey all laws above.
- Any other twelve‑turn action sequence would either disagree with at least one
  numeric snapshot in the logs or break a resource or HP constraint.

## Observable artefacts in a valid world

A valid world exposes three additional artefacts under `/app`, all encoded in
UTF‑8 and consistent with the unique twelve‑turn duel.

### 1. `/app/reconstructed_actions.txt` — action choices

- The file contains exactly 12 non‑empty lines and ends with a trailing newline.
- Each line has the form `Turn N: ACTION_NAME`.
- `N` ranges from 1 to 12, each turn number appears exactly once, and there are
  no duplicates or gaps.
- `ACTION_NAME` is one of `BARRIER_PULSE`, `SHARD_SLASH`, `SHARD_CHARGE`,
  `OVERCHANNEL`.
- Spacing and capitalization match the example exactly.

### 2. `/app/combat_timeline.json` — structured twelve‑turn view

- The top‑level JSON value is a list with exactly 12 elements.
- Each element is an object with exactly these keys:

  `turn`, `action`,
  `hp_start`, `hp_end`,
  `shards_start`, `shards_end`,
  `barrier_start`, `barrier_end`,
  `instability_start`, `instability_end`.

- `turn` is an integer in `1..12`.
- `action` is one of the four action names as an uppercase string.
- All other fields are integers.
- Entries are ordered so that an entry with `turn = N` appears before any entry
  with `turn > N`.
- For each entry, `*_start` values describe the state at the start of that
  turn, and `*_end` values describe the state after that turn’s action and
  global effects.
- This timeline matches the duel defined above and the action sequence in
  `/app/reconstructed_actions.txt` exactly.

### 3. `/app/combat_summary.txt` — scalar metrics

- The file contains exactly six non‑empty lines, followed by a single trailing
  newline and no extra blank lines.
- The lines appear in this fixed order:

  1. `total_turns: <integer>`
  2. `action_counts: BARRIER_PULSE=<int>, SHARD_SLASH=<int>, SHARD_CHARGE=<int>, OVERCHANNEL=<int>`
  3. `hp_loss_from_actions: <integer>`
  4. `hp_loss_from_instability_bleed: <integer>`
  5. `turns_with_barrier_start: <integer>`
  6. `max_instability: <integer>`

- `<integer>` denotes a plain decimal integer with no extra units.
- `total_turns` is 12.
- `action_counts` records how many times each action appears in
  `/app/reconstructed_actions.txt`, in the listed order.
- `hp_loss_from_actions` is the total HP removed by action recoil across all
  twelve turns.
- `hp_loss_from_instability_bleed` is the total HP removed in the Instability
  bleed step of the global effects across all twelve turns.
- `turns_with_barrier_start` is the number of turns whose Barrier value at the
  start of the turn is strictly greater than 0; this quantity matches the count
  of entries in `/app/combat_timeline.json` whose `barrier_start` is greater
  than 0.
- `max_instability` is the largest Instability value that appears at the start
  or end of any turn in this duel; equivalently, it is the maximum of all
  `instability_start` and `instability_end` values across the 12 entries in
  `/app/combat_timeline.json`.

These three files do not change the duel itself. They record facts implied by
the unique twelve‑turn sequence that already satisfies the combat laws and all
log constraints.
