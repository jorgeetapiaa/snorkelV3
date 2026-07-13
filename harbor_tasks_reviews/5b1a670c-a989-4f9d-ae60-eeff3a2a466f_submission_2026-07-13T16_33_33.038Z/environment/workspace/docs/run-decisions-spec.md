# Run decisions specification

Artifact path `/workspace/output/run-decisions.json`.

Produce with `extract-decisions --shift-log PATH --out PATH`. Flag details in `/workspace/docs/cli-interface.md`.

## Top level fields

| Field | JSON type | Rule |
| --- | --- | --- |
| `archive_version` | string | Always `2025.03` |
| `generated_at` | string | Midnight UTC on the newest `logged_at` date in the shift log |
| `rejected_notes` | array of strings | Always include both `volume-3-draft-bulletin-codes` and `volume-3-legacy-trim-table`, sorted ascending |
| `decisions` | array of objects | One row per shift log entry sorted by `run_id` ascending |

## Decision row fields

| Field | JSON type | Example |
| --- | --- | --- |
| `run_id` | string | `run-bp-0312` |
| `pendulum_set` | string | `heavy_bob` or `light_bob` copied from shift log |
| `cable_pack` | string | `steel` or `nylon` copied from shift log |
| `status` | string | `included` or `excluded` |
| `exclusion_code` | string or null | Bulletin code when excluded, otherwise null |
| `trim_points` | integer count | Leading profile rows to drop before analysis. Example `8` not an array of indices |
| `calibration_source` | string | `shift_header`, `handbook_cable_sag_override`, or `excluded` |

## Policy sources

Apply volume 1 defaults first, then volume 2 scoped exceptions. Volume 3 drafts are rejected for trim unless volume 2 explicitly reinstates them.

## Formatting

Write pretty JSON with two space indent and a trailing newline.

Validate against `/workspace/schemas/run-decisions.schema.json`.

If `BALLISTIC_LAB_SKIP_CORPUS` is set in the environment, `extract-decisions` must write an error to stderr and exit non-zero before parsing the shift log.
