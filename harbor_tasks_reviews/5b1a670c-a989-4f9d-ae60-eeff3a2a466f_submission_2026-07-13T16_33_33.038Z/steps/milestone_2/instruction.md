Keep `/workspace/output/run-decisions.json` from milestone 1 byte intact.

Produce `/workspace/output/profile-analysis.json` using subcommand `analyze-profiles` with flags `--decisions /workspace/output/run-decisions.json`, `--shift-log /workspace/data/operator-shift-log.jsonl`, and `--out /workspace/output/profile-analysis.json`. Full CLI table is in `/workspace/docs/cli-interface.md`.

Shape is in `/workspace/docs/profile-analysis-spec.md`. Validate against `/workspace/schemas/profile-analysis.schema.json`. Method selection and numeric rules are in `/workspace/docs/method-handbook.md` and `/workspace/docs/validation-rubric.md`.

Apply each run's `trim_points` before computing `snr_rad` or any other profile metric.

Output must be pretty JSON with two space indent and a trailing newline.

If `BALLISTIC_LAB_SKIP_ANALYSIS` is set, the CLI must write an error to stderr and exit non-zero before reading profile CSV files.

Cable sag, steel chamber stress when pressure is strictly below 22.0, stretch multipliers, and the energy divisor all come from `/workspace/docs/method-handbook.md`.
