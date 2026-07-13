The ballistic pendulum archive under `/workspace/docs/operator-corpus/` decides which lab runs are usable.

Produce `/workspace/output/run-decisions.json` using subcommand `extract-decisions` with flags `--shift-log /workspace/data/operator-shift-log.jsonl` and `--out /workspace/output/run-decisions.json`. Full CLI table is in `/workspace/docs/cli-interface.md`.

Shape and field rules are in `/workspace/docs/run-decisions-spec.md`. Validate against `/workspace/schemas/run-decisions.schema.json`. Start from `/workspace/docs/lab-handover-index.md`.

Build `/workspace/bin/ballistic-lab` from `/workspace/cmd/ballistic-lab/main.go`. Output must be pretty JSON with two space indent and a trailing newline.

If `BALLISTIC_LAB_SKIP_CORPUS` is set, the CLI must write an error to stderr and exit non-zero before parsing the shift log.
