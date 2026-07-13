# Profile analysis specification

Artifact path `/workspace/output/profile-analysis.json`.

Produce with `analyze-profiles --decisions PATH --shift-log PATH --out PATH`. Flag details in `/workspace/docs/cli-interface.md`.

Drop each run's `trim_points` leading profile rows before computing `snr_rad`, peak swing angle, peak stability, and muzzle energy. See `/workspace/docs/method-handbook.md`.

## Top level fields

| Field | JSON type | Rule |
| --- | --- | --- |
| `generated_at` | string | Same midnight UTC rule as run decisions |
| `runs` | array of objects | One row per included decision sorted by `run_id` ascending |
| `summary` | object | Counts and method tallies |

## Run row fields

| Field | JSON type | Example |
| --- | --- | --- |
| `run_id` | string | `run-bp-0408` |
| `method_id` | string | `ballistic_fit` |
| `peak_angle_rad` | number | Three decimal places |
| `muzzle_energy_j` | number | Four decimal places |
| `plateau_points` | integer count | Number of tail rows used for equilibrium. Example `15` |
| `snr_rad` | number | Two decimal places |

## Summary object fields

| Field | JSON type | Example |
| --- | --- | --- |
| `included_runs` | integer count | Included decision rows analyzed |
| `excluded_runs` | integer count | Excluded decision rows skipped |
| `method_counts` | object | Observed method ids only, sorted ascending; omit keys with zero count. Values are integers ≥ 1 |

## Formatting

Pretty JSON with two space indent and trailing newline.

Validate against `/workspace/schemas/profile-analysis.schema.json`.

If `BALLISTIC_LAB_SKIP_ANALYSIS` is set in the environment, `analyze-profiles` must write an error to stderr and exit non-zero before reading profile CSV files.
