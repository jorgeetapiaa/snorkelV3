# Excel XLSX Formula Cache — Output Contract

## Architecture

Polyglot pipeline under `/app`: Java orchestration (`excel-xlsx-formula-cache` JAR) calls native codec (`libxlsxfc_core.so`) for workbook shard parsing, formula chain recalc, and cache stale audit. Four commands share manifest JSON, dependency-series CSV, schema evolution guide, and lane config inputs. Protected inputs: bundled fixtures, this contract, and `/app/scripts/run_integration_tests.sh`.

## Shared conventions

- All artifacts are UTF-8 JSON objects written under the supplied `--out` directory.
- Digest fields use **SHA-256** (FIPS 180-4) over UTF-8 input unless a definition states otherwise. Hex output is lowercase. Raw 32-byte digests are never emitted directly except as intermediate chaining steps noted below.
- Rounding: ingest and audit window metrics to 4 decimal places unless a field specifies otherwise; manifest cell values to 6 decimal places.
- Config tolerances live in per-lane JSON under `/app/fixtures/config/`.
- Schema evolution guide: `/app/fixtures/docs/schema_evolution_guide.md` (exceeds 400,000 characters). Override resolution, conditional filters, and command coverage are defined in **Schema evolution guide override semantics** below.

## CLI

- Binary: `java -Djava.library.path=/app/native -jar /app/java/build/libs/excel-xlsx-formula-cache-1.0.0.jar`
- Failure exit code: non-zero (usage errors exit `2`)

| command | success sentinel (stdout) | output file |
| --- | --- | --- |
| ingest-xlsx-workbook | `XLSXFC_INGEST_OK` | `workbook_ingest_report.json` |
| recalc-formula-chain | `XLSXFC_RECALC_OK` | `formula_recalc_audit.json` |
| audit-formula-cache | `XLSXFC_CACHE_OK` | `cache_stale_audit.json` |
| export-recalc-manifest | `XLSXFC_MANIFEST_OK` | `recalc_manifest_bundle.json` |

## ingest-xlsx-workbook

Flags: `--workbook-shard`, `--manifest`, `--rulebook`, `--config`, `--out`

### workbook_ingest_report.json

| field | type | notes |
| --- | --- | --- |
| workbook_lane_id | string | from manifest |
| recalc_window | number | effective window; see **Schema evolution guide override semantics** |
| persistence_slot | string | workbook codec persistence identifier; see **Persistence-slot encoding** |
| total_formula_cells | number | aggregate formula cell count (4 d.p.) |
| shared_string_manifest | array | one row per manifest shared-string entry, manifest order |

Each `shared_string_manifest` row:

| field | type | notes |
| --- | --- | --- |
| shared_string_index | string | from manifest |
| cell_weight | number | window apex index (4 d.p.); see **Shared-string window integration** |
| formula_token | number | window integration token (4 d.p.) |
| cache_share_pct | number | share of total formula cells; rows sum to 100 within `cache_share_pct_tolerance` |

| invariant | requirement |
| --- | --- |
| ordering | `shared_string_index` order matches manifest `shared_string_manifest` |
| totals | `total_formula_cells` equals sum of `formula_token` (4 d.p.) |
| policy | `recalc_window` and codec outputs honor guide appendices S–T |
| persistence_slot | see **Persistence-slot encoding** below |
| cell_weight / formula_token | see **Shared-string window integration** below |

## recalc-formula-chain

Flags: `--dependency-series`, `--manifest`, `--rulebook`, `--config`, `--out`

Dependency series CSV columns: `delta_lag_ms`, `delta_coef`.

### formula_recalc_audit.json

| field | type | notes |
| --- | --- | --- |
| workbook_lane_id | string | from manifest |
| recalc_intercept | number | recalc fit intercept |
| recalc_slope | number | recalc fit slope |
| recalc_curvature | number | recalc fit curvature |
| bonus_multiplier | number | effective bonus; see **Schema evolution guide override semantics** |
| residual_sum_squares | number | unweighted RSS over retained series rows |
| recalc_pass | bool | `true` when fit succeeds under guide policy and `residual_sum_squares < rss_limit` |

| tolerance key | config field |
| --- | --- |
| intercept | `recalc_intercept_tolerance` |
| slope (relative) | `recalc_slope_tolerance_frac` |
| curvature (relative) | `recalc_curvature_tolerance_frac` |
| RSS | `recalc_tolerance` |
| pass ceiling | `rss_limit` |

Preprocessing follows **Schema evolution guide override semantics**. Coefficients and RSS must match the **Recalc model form** below within config tolerances.

## audit-formula-cache

Flags: `--workbook-shard`, `--manifest`, `--rulebook`, `--config`, `--out`

### cache_stale_audit.json

| field | type | notes |
| --- | --- | --- |
| workbook_lane_id | string | from manifest |
| recalc_window | number | effective window; see **Schema evolution guide override semantics** |
| cache_pass | bool | `true` when audit policy passes |
| dependency_chain_digest | string | 64-char lowercase hex; see **Dependency-chain digest** |
| shared_string_manifest | array | one row per manifest entry, manifest order |
| residual_workbook_shards | array | full workbook shard echo (see below) |

Each audit `shared_string_manifest` row:

| field | type | notes |
| --- | --- | --- |
| shared_string_index | string | from manifest |
| cell_weight | number | window apex index (4 d.p.); see **Shared-string window integration** |
| stale_span | number | half-amplitude span on part index (4 d.p.); see **Cache stale audit metrics** |
| stale_residual | number | stale residual metric (4 d.p.); see **Cache stale audit metrics** |
| assigned_shared_string_index | string | assigned index token; see **Cache stale audit metrics** |
| snr_db | number | signal metric from `stale_residual` (6 d.p.); see **Cache stale audit metrics** |

### residual_workbook_shards

| invariant | requirement |
| --- | --- |
| scope | **every** row from the input workbook shard CSV |
| exclusion | none — includes rows inside and outside manifest windows |
| shape | `{part_index, cell_weight}` per CSV row |
| ordering | ascending `part_index` |
| values | `part_index` and `cell_weight` match the shard file |

| tolerance key | config field |
| --- | --- |
| index metrics | `part_index_tolerance` |
| stale residual | `stale_residual_tolerance` |

## export-recalc-manifest

Flags: `--batch-manifest`, `--rulebook`, `--fixtures-root`, `--out`

Primary batch: `/app/fixtures/batch/excel-xlsx_campaign_batch.json` — lanes `workbook_lane_alpha`, `workbook_lane_beta`, `workbook_lane_gamma`.

### recalc_manifest_bundle.json

| field | type | notes |
| --- | --- | --- |
| workbook_batch_id | string | from batch manifest |
| entry_count | int | number of batch entries (3 on primary batch) |
| all_pass | bool | `true` only when every entry has `recalc_pass` true |
| mean_rss | number | arithmetic mean of per-entry `residual_sum_squares` |
| worst_rss | number | maximum per-entry `residual_sum_squares` |
| entries | array | one object per batch lane |

Each `entries` row:

| field | type | notes |
| --- | --- | --- |
| workbook_lane_id | string | lane identifier |
| recalc_pass | bool | lane recalc pass flag |
| residual_sum_squares | number | lane RSS |
| dependency_dag | array | `{cell_ref, depends_on}` rows sorted ascending by `cell_ref` |
| cell_values | array | `{cell_ref, numeric_value}` rows sorted ascending by `cell_ref` |

| field | type | notes |
| --- | --- | --- |
| cell_ref | string | `{workbook_lane_id}!{shared_string_index}` |
| depends_on | string array | prior `cell_ref` values in window-start sort order |
| numeric_value | number | lane recalc evaluation at window start (6 d.p.) |

| invariant | requirement |
| --- | --- |
| Layer B coverage | every bundled lane entry includes both `dependency_dag` and `cell_values` |
| cell value check | each `numeric_value` within `cell_value_tolerance` (default 0.05) of that lane's recalc fit |
| rollup | `mean_rss` and `worst_rss` derived from entry `residual_sum_squares` values |
| digest link | `dependency_chain_digest` in cache audit matches **Dependency-chain digest** for the same lane and guide |

## Schema evolution guide override semantics

Guide path: `/app/fixtures/docs/schema_evolution_guide.md`. Every command that accepts `--rulebook` must apply these rules to the supplied guide text before emitting outputs.

### Override line format

Appendix and shard entries use this token shape (case-insensitive match on the identifier prefix):

| field | line pattern | scope key |
| --- | --- | --- |
| `recalc_window` | `{workbook_lane_id} recalc_window=**value**` | manifest `workbook_lane_id` |
| `bonus_multiplier` | `{workbook_lane_id} bonus_multiplier=**value**` | manifest `workbook_lane_id` |
| `cache_stale_ceiling` | `{workbook_lane_id} cache_stale_ceiling=**value**` | manifest `workbook_lane_id` |
| `shared_string_bias` | `{sheet_profile_id} shared_string_bias=**value**` | manifest `sheet_profile_id` |

`value` is a decimal numeral (scientific notation allowed). The `**` markers are literal in guide text.

### Last-match resolution

Scan the **entire** guide from first byte to last. For each override field, collect every line whose scope key equals the active manifest identifier. The **last** matching line in file order is the effective value. Earlier lines are ignored once a later match exists.

| field | fallback when no guide line matches |
| --- | --- |
| `recalc_window` | manifest `recalc_window` |
| `bonus_multiplier` | manifest `bonus_multiplier` |
| `cache_stale_ceiling` | `0.0` (ceiling inactive) |
| `shared_string_bias` | `0.0` (bias inactive) |

### Conditional application

| field | applies when | effect |
| --- | --- | --- |
| `recalc_window` | always after resolution | overwrites ingest/audit `recalc_window` and enters **Dependency-chain digest** |
| `bonus_multiplier` | always after resolution | exported in `formula_recalc_audit.json`; does not alter recalc fit coefficients |
| `cache_stale_ceiling` | resolved value **> 0** | drop dependency-series rows where `delta_coef` **>** ceiling before **Recalc model form** fit |
| `cache_stale_ceiling` | resolved value **≤ 0** or absent | retain all dependency-series rows (no ceiling filter) |
| `shared_string_bias` | resolved value **≠ 0** | multiply each retained `delta_lag_ms` by the bias before fit |
| `shared_string_bias` | resolved value **= 0** or absent | leave `delta_lag_ms` unchanged |

Override resolution is independent per field: a lane may inherit manifest `recalc_window` while still picking up a later `cache_stale_ceiling` line, and vice versa.

### Command coverage

| command | required overrides |
| --- | --- |
| ingest-xlsx-workbook | `recalc_window` |
| recalc-formula-chain | `bonus_multiplier`, `cache_stale_ceiling`, `shared_string_bias` |
| audit-formula-cache | `recalc_window` (stale metrics and digest) |
| export-recalc-manifest | all of the above per bundled lane |

## Computed field definitions

These definitions specify the exact observable values verified for persistence slots, ingest window metrics, and recalc fits.

### Persistence-slot encoding

Hash: **SHA-256** over UTF-8 bytes (standard SHA-256, not HMAC).

Given `workbook_lane_id`, workbook shard row count `N`, and the first `part_index` after sorting shard rows ascending:

1. Form `rel = "{workbook_lane_id}|{N}|{first_part_index:.6f}"` — pipe-separated, six digits after the decimal, no thousands separators.
2. Let `digest = SHA-256(UTF-8 bytes of rel)` (32-byte raw digest).
3. Let `prefix` be bytes `digest[0..3]` interpreted as an unsigned 32-bit **big-endian** integer.
4. Emit `persistence_slot = "{prefix:08x}:{rel}"` — lowercase hex, zero-padded to 8 digits, colon, then literal `rel`.

Example shape: `a1b2c3d4:workbook_lane_alpha|42|2.180000`

The same `persistence_slot` must appear in ingest exports for the shard.

### Dependency-chain digest

Hash: **double SHA-256** — second hash operates on the raw 32-byte output of the first hash (not hex text).

1. Let `rate` be the effective `recalc_window` from **Schema evolution guide override semantics** for the manifest `workbook_lane_id`.
2. Let `tone_order` be the list of `shared_string_index` values from the manifest `shared_string_manifest` array in file order.
3. Build a JSON object with **exactly these keys in this order**:
   - `workbook_lane_id` — string from manifest
   - `recalc_window` — numeric `rate` (JSON number, not string)
   - `tone_order` — string array from step 2
4. Serialize with compact JSON: no spaces, `separators=(",", ":")`. Example shape: `{"workbook_lane_id":"workbook_lane_alpha","recalc_window":0.15,"tone_order":["impurity_A","analyte","impurity_B"]}`
5. Let `d1 = SHA-256(UTF-8 bytes of the serialized JSON)` → 32-byte digest.
6. Emit `dependency_chain_digest = SHA-256(d1).hexdigest()` — lowercase hexadecimal, 64 characters.

The digest must be reproducible from manifest file order, resolved guide policy, and manifest lane id alone.

### Shared-string window integration

For each manifest `shared_string_manifest` row, let `start = window_start_part_index` and `end = garbage_row_priority`. Use workbook shard samples with `part_index` in `[start, end]` inclusive, sorted by `part_index`.

| output field | definition |
| --- | --- |
| **cell_weight** | `part_index` of the sample whose shard `cell_weight` value is maximum in the window (4 d.p.). This is the apex index, not peak amplitude. |
| **baseline** | linear function from interpolated shard `cell_weight` at `start` to interpolated value at `end`; piecewise linear between adjacent samples |
| **formula_token** | trapezoidal integral of `(cell_weight(t) - baseline(t))` over window samples in index order (4 d.p.) |
| **cache_share_pct** | `100 × formula_token / sum(formula_token)` across manifest rows (4 d.p.); sum is 100 within `cache_share_pct_tolerance` |
| **total_formula_cells** | sum of all `formula_token` values (4 d.p.) |

Ingest and cache audit both use this window integration for `cell_weight` on their respective `shared_string_manifest` rows.

### Recalc model form

Dependency series columns: `delta_lag_ms` (lag `u`), `delta_coef` (coefficient `h`).

**Preprocessing** — apply **Schema evolution guide override semantics** before fit evaluation:

- When resolved `cache_stale_ceiling > 0`, drop rows where `delta_coef` exceeds that ceiling.
- When resolved `shared_string_bias ≠ 0`, multiply each retained `delta_lag_ms` by that bias.

Let `n` be retained row count and `G = global_player_count` from the manifest. Each retained row has weight `w = 1 / G`.

**Basis:**

`h = recalc_intercept + recalc_slope / u + recalc_curvature × u`

**Stage 1** — weighted regression of `h` on `x = 1/u` with weight `w` on every row:

- `recalc_slope = (n·S_{xh} - S_x·S_h) / (n·S_{xx} - S_x²)`
- `recalc_intercept = (S_h - recalc_slope·S_x) / n`

where `S_x = Σ w·x`, `S_h = Σ w·h`, `S_{xx} = Σ w·x²`, `S_{xh} = Σ w·x·h`.

**Stage 2** — weighted slope of residuals on `u` with the same weight `w`:

- `resid = h - (recalc_intercept + recalc_slope / u)`
- `recalc_curvature = (n·T_{ur} - T_u·T_r) / (n·T_{uu} - T_u²)`

where `T_u = Σ w·u`, `T_r = Σ w·resid`, `T_{uu} = Σ w·u²`, `T_{ur} = Σ w·u·resid`. Only this curvature slope enters the basis; no stage-2 intercept is added.

**Residual sum of squares** — unweighted over retained rows:

`residual_sum_squares = Σ (h - (recalc_intercept + recalc_slope / u + recalc_curvature × u))²`

`recalc_pass` is true when coefficients and RSS match within config tolerances and `residual_sum_squares < rss_limit`.

Layer B `numeric_value` for each manifest row: evaluate the basis at `u = window_start_part_index` (6 d.p.).

### Cache stale audit metrics

For each audit `shared_string_manifest` row, use the same window bounds as **Shared-string window integration**: `start = window_start_part_index`, `end = garbage_row_priority`, with shard samples in `[start, end]` inclusive.

Let `cell_weight` be the apex index from window integration (same definition as ingest).

| output field | definition |
| --- | --- |
| **stale_span** | half-amplitude span on `part_index`: let `peak = max(shard cell_weight)` in the window and `threshold = peak / 2`; among samples with `cell_weight ≥ threshold`, let `left` be the minimum `part_index` and `right` the maximum `part_index`; if at least one sample meets the threshold then `stale_span = max(right - left, 1e-6)`, otherwise `stale_span = max(end - start, 1e-6)`; round to 4 decimal places |
| **stale_residual** | with `dominant = cell_weight` (apex index) and `span = stale_span`: `stale_residual = (recalc_window × 10⁶) / (5.54 × (dominant / span)²)` when the denominator is positive, else `0`; round to 4 decimal places; `recalc_window` from **Schema evolution guide override semantics** |
| **assigned_shared_string_index** | `"{shared_string_index}_T{k}"` where `k` is the 1-based row index in manifest order |
| **snr_db** | `20 × log₁₀(stale_residual)` when `stale_residual > 0`, else `-120`; round to 6 decimal places |

`cache_pass` is true when all rows satisfy these values within `part_index_tolerance` and `stale_residual_tolerance` from the config file.

## Cross-artifact invariants

| id | requirement |
| --- | --- |
| INV1 | `recalc_window` consistent across ingest, cache audit, and **Dependency-chain digest** for the same lane and guide |
| INV2 | `persistence_slot` from ingest matches workbook codec output for the same shard |
| INV3 | `shared_string_manifest` row order matches manifest file order in ingest and cache audit |
| INV4 | `bonus_multiplier` in recalc audit reflects guide-overridden manifest policy, not raw manifest default when guide defines a later entry |
| INV5 | Bundled batch export `all_pass`, `mean_rss`, and `worst_rss` agree with per-entry recalc results |

## Generalization

Requirements apply to every valid manifest, workbook shard, and dependency series the tools accept, not only `workbook_lane_alpha`. Alternate guide corpora and lanes may be supplied outside the bundled fixture tree with the same override and export conventions.

## Protected artifacts

Do not modify `/app/fixtures`, `/app/scripts/run_integration_tests.sh`, or `/app/docs/output-contract.md`.
