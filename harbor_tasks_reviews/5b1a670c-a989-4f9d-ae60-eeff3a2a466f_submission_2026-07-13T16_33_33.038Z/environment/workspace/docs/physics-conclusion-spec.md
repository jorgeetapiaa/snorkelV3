# Physics conclusion specification

Artifact path `/workspace/output/physics-conclusion.json`.

Produce with `validate-trends --decisions PATH --analysis PATH --out PATH`. Flag details in `/workspace/docs/cli-interface.md`.

## Top level fields

| Field | JSON type | Rule |
| --- | --- | --- |
| `generated_at` | string | Match `generated_at` from prior milestone artifacts |
| `hypothesis_id` | string | Always `H-bp-uniform-energy` |
| `supports_hypothesis` | boolean | See validation rubric |
| `outlier_run_ids` | array of strings | Included heavy bob runs whose `method_id` is not `ballistic_fit`, sorted ascending |
| `outlier_reason` | string or null | `non_ballistic_fit_method` when `outlier_run_ids` is non-empty, otherwise null |
| `trend` | object | Mean muzzle energy values and direction |
| `notes` | array of strings | Sorted ascending. May include `method_outlier_present`, `heavy_energy_spread_exceeded`, or `light_bob_negative_energy` when any included light bob energy is negative |

## Trend block

| Field | JSON type | Rule |
| --- | --- | --- |
| `heavy_bob_mean_energy` | number | Mean `muzzle_energy_j` for heavy bob runs, four decimals |
| `light_bob_mean_energy` | number | Mean for light bob runs, four decimals |
| `direction` | string | `light_bob_higher`, `heavy_bob_higher`, or `flat` |

Trend means include every included heavy bob or light bob run from profile analysis even when that run appears in `outlier_run_ids`.

Direction uses a 0.0025 J gap threshold between heavy bob and light bob means.

## Formatting

Write pretty JSON with two space indent and a trailing newline.

Validate against `/workspace/schemas/physics-conclusion.schema.json`.

If `BALLISTIC_LAB_SKIP_VALIDATION` is set in the environment, `validate-trends` must write an error to stderr and exit non-zero before reading decisions or analysis files.
