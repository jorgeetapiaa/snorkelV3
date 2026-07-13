# Ballistic pendulum lab handover

Start with `/workspace/docs/operator-corpus/volume-1-binding-policy.md` for bulletin exclusions and default calibration.

Scoped trim and handbook overrides live in `/workspace/docs/operator-corpus/volume-2-scoped-exceptions.md`.

Volume 3 legacy trim notes are drafts only unless volume 2 reinstates a row.

Analysis methods and muzzle energy calculations are in `/workspace/docs/method-handbook.md`.

Output shapes and CLI flags are in

- `/workspace/docs/cli-interface.md`
- `/workspace/docs/run-decisions-spec.md`
- `/workspace/docs/profile-analysis-spec.md`
- `/workspace/docs/physics-conclusion-spec.md`

Build the Go CLI with `make -C /workspace bin/ballistic-lab`.

Shift log path `/workspace/data/operator-shift-log.jsonl`.

Profile CSV files live under `/workspace/data/profiles/`.
