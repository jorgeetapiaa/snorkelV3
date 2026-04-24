Normative contract for `/workspace/semiconductor_fab_contamination_adjudicator.py`. `instruction.md` gives intent; this file and `tests/test_outputs.py` resolve ambiguity, and tests win on conflict.

## Invocation

`python /workspace/semiconductor_fab_contamination_adjudicator.py adjudicate --events <ABS.ndjson> --policy <ABS.json> --output <ABS.json>`

- `--events`, `--policy`, `--output` must be absolute paths.
- `events` and `policy` must exist.
- output parent directory must already exist.
- failure path: print one stderr line beginning with `ERROR:` and exit non-zero.

## Event stream

Input is UTF-8 NDJSON. Blank lines are ignored. Every non-blank line must be a JSON object.

Only these kinds are processed:
- `lot_started`
- `wafer_processed`
- `particle_sample`
- `recipe_change`
- `chamber_clean_start`
- `chamber_clean_end`
- `lot_finished`

Any other kind is silently ignored.

`ts` accepts integer or numeric string, must parse to integer >= 0.

## Policy

Top-level object:
- `format` must be 1
- `max_sample_age_sec` positive integer
- `products` map
- `recipes` map
- `chambers` array of known chamber ids

`products[product]` fields:
- `warn_ppc` number
- `hard_ppc` number
- `max_warn_events` integer >= 0
- `allowed_unpaired_wafers` integer >= 0

Require `warn_ppc < hard_ppc`.

`recipes[recipe]` fields:
- `particle_multiplier` positive finite number

## Event shapes

`lot_started` required keys:
`kind, ts, lot_id, chamber_id, product, initial_recipe, claimed_disposition`

Constraints:
- lot_id unique for `lot_started`
- chamber_id in policy chambers
- product in policy products
- initial_recipe in policy recipes
- claimed_disposition in `release|review|scrap`

`wafer_processed` required keys:
`kind, ts, lot_id, chamber_id, wafer_id, stage`
- stage in `pre|post`
- unknown lot_id rows are ignored
- chamber must match the started lot chamber or error
- duplicates of `(lot_id, wafer_id, stage)` keep first by file order

`particle_sample` keys:
`kind, ts, chamber_id, ppc`
- chamber must be known
- ppc finite number and >= 0

`recipe_change` keys:
`kind, ts, lot_id, to_recipe`
- unknown lot ignored
- to_recipe must exist in policy recipes
- ordered by `(ts,file_order)`

`chamber_clean_start` / `chamber_clean_end` keys:
`kind, ts, chamber_id`
- chamber must be known
- build clean windows from sorted events:
  - start when not open
  - end closes current window
  - repeated starts while open are ignored
  - end without open is ignored
  - open window at EOF closes at +infinity for containment checks

`lot_finished` keys:
`kind, ts, lot_id`
- keep first per lot in file order

## Exposure and wafer pairing

For each lot, group wafers by `wafer_id`.

- Pairing:
  - pre and post both present with `post.ts >= pre.ts` => paired wafer
  - otherwise unpaired wafer
- Evaluation timestamp:
  - paired wafer uses post.ts
  - unpaired wafer uses available stage timestamp

At evaluation ts:
1. If ts inside any clean window for chamber (half-open start-inclusive, end-exclusive), wafer counts as unknown exposure.
2. Else pick latest particle sample on same chamber with `sample.ts <= eval_ts` and `eval_ts - sample.ts <= max_sample_age_sec`.
3. If none, unknown exposure.
4. Else determine active recipe at eval_ts:
   - start with lot initial_recipe
   - apply lot recipe_change events with `ts <= eval_ts` in `(ts,file_order)` order
5. effective_ppc = sample.ppc * recipe_multiplier
6. classify event:
   - hard if effective_ppc >= hard_ppc
   - warn if effective_ppc >= warn_ppc and < hard_ppc
   - clean otherwise

## Disposition precedence

For each lot compute:
- `warn_exposure_events`
- `hard_exposure_events`
- `unknown_exposure_events`
- `unpaired_wafers`
- `total_wafers`
- `paired_wafers`

Computed disposition precedence:
1. `scrap` if `hard_exposure_events > 0`
2. `indeterminate` if `unknown_exposure_events > 0`
3. `review` if `total_wafers == 0` or `warn_exposure_events > max_warn_events` or `unpaired_wafers > allowed_unpaired_wafers`
4. `release` otherwise

`responsible_recipe`:
- recipe active at earliest hard exposure; else earliest warn exposure; else null

`processing_window_sec`:
- from earliest wafer event ts in lot to `lot_finished.ts` if present else latest wafer event ts
- if no wafer events, 0
- negative values clamp to 0

## Output

Top-level keys exactly:
- `format` (1)
- `report_digest`
- `lots`
- `chambers`
- `summary`

`lots`: sorted by `lot_id`, each object keys exactly:
- `lot_id`, `chamber_id`, `product`, `claimed_disposition`, `computed_disposition`,
- `total_wafers`, `paired_wafers`, `unpaired_wafers`,
- `warn_exposure_events`, `hard_exposure_events`, `unknown_exposure_events`,
- `responsible_recipe`, `responsible_chamber`, `processing_window_sec`

`chambers`: sorted by `chamber_id`, include only touched chambers (lots or samples or clean events). Keys:
- `chamber_id`, `lots_seen`, `scrap_lots`, `review_lots`, `indeterminate_lots`,
- `avg_effective_ppc`, `max_effective_ppc`

A chamber-level effective ppc aggregate uses every wafer that had a known sample (warn/hard/clean), rounded HALF_UP to 4dp, null if none.

`summary` keys:
- `total_lots`, `release`, `review`, `scrap`, `indeterminate`,
- `claim_mismatch_rate`, `known_exposure_events`, `unknown_exposure_events`

`claim_mismatch_rate = lots where claimed_disposition != computed_disposition / total_lots`, HALF_UP 4dp, null if no lots.

`report_digest` is lowercase SHA-256 hex over canonical JSON serialization of:
`{"lots": lots, "chambers": chambers, "summary": summary}`
using `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.

Write output as canonical JSON (`sort_keys=True`, compact separators, ensure_ascii=False) plus exactly one trailing newline.
