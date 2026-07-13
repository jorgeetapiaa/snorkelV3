Keep `/workspace/output/run-decisions.json` and `/workspace/output/profile-analysis.json` from earlier milestones byte intact.

Produce `/workspace/output/physics-conclusion.json` using subcommand `validate-trends` with flags `--decisions /workspace/output/run-decisions.json`, `--analysis /workspace/output/profile-analysis.json`, and `--out /workspace/output/physics-conclusion.json`. Full CLI table is in `/workspace/docs/cli-interface.md`.

Shape is in `/workspace/docs/physics-conclusion-spec.md`. Validate against `/workspace/schemas/physics-conclusion.schema.json`. Hypothesis thresholds are in `/workspace/docs/validation-rubric.md`.

Trend means include every included heavy_bob or light_bob run from profile analysis even when that run appears in `outlier_run_ids`.

Output must be pretty JSON with two space indent and a trailing newline.

If `BALLISTIC_LAB_SKIP_VALIDATION` is set, the CLI must write an error to stderr and exit non-zero before reading decisions or analysis files.

Direction uses the 0.0025 J gap in `/workspace/docs/physics-conclusion-spec.md`. Heavy bob method outliers still contribute to trend means.
