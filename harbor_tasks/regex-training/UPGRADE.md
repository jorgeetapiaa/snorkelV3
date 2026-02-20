# Regex Training Upgrades (V2-V6)

This document defines five harder upgrade versions for `regex-training`.  
Each version includes implementation-facing requirements: added resources, rules/constraints, and success criteria.
All versions preserve the same interactive harness-first style as `tasks/regex-golf-challenge` while increasing task hardness.
They are designed as extensions of the base runtime contract: `/app/harness.py`, `/app/levels/level-*/{include.txt,exclude.txt,budget.txt,requirements.md}`, and `/app/answers.txt`.

---

## V2 - Adversarial Data and Tight Budgets

### Difficulty Goal
Increase false-positive risk by adding confounding negatives and stricter regex length budgets.

### Additional Resources
- `/app/levels/level-*/include_edge.txt` - additional positive edge cases.
- `/app/levels/level-*/exclude_adversarial.txt` - curated hard negatives that trick broad patterns.
- `/app/levels/level-*/budget.txt` - strict per-level budget override.

### New Rules and Constraints
- Final level dataset is the union of:
  - `include.txt` + `include_edge.txt`,
  - `exclude.txt` + `exclude_adversarial.txt`.
- Character budgets are reduced by 20-35% relative to base levels.
- No empty alternatives (`|`) that admit blank matches.
- Anchors must be used where level requirements imply full-structure matching.

### Success Criteria
- All levels pass against expanded include/exclude sets.
- No submitted regex exceeds `budget.txt` for its level.
- Regexes remain semantically precise (zero adversarial false positives).
- Harness completion artifacts are produced exactly as in base version.

---

## V3 - Engine Portability and Syntax Constraints

### Difficulty Goal
Force deliberate regex design under engine-specific constraints and portability checks.

### Additional Resources
- `/app/engine_policy.yaml` - allowed/disallowed constructs per level.
- `/app/validators/python_re_check.py` - Python `re` compatibility validator.
- `/app/validators/pcre2_check.sh` - PCRE2 compatibility validator.
- `/app/levels/level-*/engine_target.txt` - required engine mode (`python_re`, `pcre2`, or `dual`).

### New Rules and Constraints
- Each level declares its engine target in `engine_target.txt`.
- For `dual` levels, pattern must compile and pass in both validators.
- Disallowed tokens in `engine_policy.yaml` must not appear (for example, engine-specific shortcuts).
- Backtracking-prone constructs may be banned in selected levels.

### Success Criteria
- Every submitted pattern passes compile + semantic checks under required engine target(s).
- Patterns violate no `engine_policy.yaml` restrictions.
- All levels still satisfy include/exclude exactness and budget constraints.
- Completion markers include per-level engine validation status.

---

## V4 - Stateful Multi-Round Dependency

### Difficulty Goal
Require cross-level reasoning by making later levels depend on validated structure from earlier submissions.

### Additional Resources
- `/app/level_dependencies.json` - dependency graph and transformation rules.
- `/app/harness_state.db` - harness-managed state store (write by harness only).
- `/app/levels/level-4/derived_requirements.md`
- `/app/levels/level-5/derived_requirements.md`

### New Rules and Constraints
- Level 4 and 5 requirements are partially derived from capture groups/backreferences used in levels 2-3.
- Harness records canonicalized AST-like pattern summaries for prior levels.
- If earlier regex does not expose required structure (for example, named groups), later levels are auto-failed.
- Agent may not edit `harness_state.db` or dependency files.

### Success Criteria
- Levels 1-3 pass independently.
- Levels 4-5 pass both semantic checks and dependency checks from `level_dependencies.json`.
- State integrity checks confirm dependency chain was produced by real harness progression.
- `/app/.harness_completed` includes dependency verification hashes.

---

## V5 - Scale, Performance, and ReDoS Resistance

### Difficulty Goal
Stress runtime performance and penalize catastrophic backtracking behavior.

### Additional Resources
- `/app/perf/large_include.txt` and `/app/perf/large_exclude.txt` (100k+ lines combined).
- `/app/perf/redos_payloads.txt` - known pathological strings.
- `/app/perf/perf_limits.yaml` - per-level latency and throughput thresholds.
- `/app/validators/perf_runner.py` - deterministic performance harness.

### New Rules and Constraints
- Submitted regexes are benchmarked on large corpora and adversarial payloads.
- Per-level median match time and p95 latency must remain within `perf_limits.yaml`.
- Patterns that timeout, trigger exponential blowups, or exceed memory caps fail.
- Atomic grouping or equivalent safe design is required on designated levels.

### Success Criteria
- Semantic correctness still passes on functional datasets.
- Performance thresholds pass for all levels:
  - max median latency per line,
  - max p95 latency,
  - no timeout on `redos_payloads.txt`.
- Validator reports no catastrophic-backtracking signature.
- Harness emits `/app/.harness_perf_report.json` with passing metrics.

---

## V6 - Hidden Evaluation and Tamper-Resistant Verification

### Difficulty Goal
Harden against shortcut strategies using hidden tests, integrity proofing, and execution provenance checks.

### Additional Resources
- `/app/hidden_seed_config.enc` - encrypted seed config (harness-only).
- `/app/validators/integrity_guard.py` - file/process integrity verifier.
- `/app/.runtime_proof/` - runtime provenance directory created by harness.
- `/app/levels/level-*/public_manifest.json` - public metadata only (not full hidden sets).

### New Rules and Constraints
- Public include/exclude files are partial; hidden cases are generated at runtime from encrypted seeds.
- Harness binds submissions to process/session fingerprints and command-line provenance.
- Any direct write to completion artifacts outside harness flow is treated as tampering.
- File hashes for all protected resources are checked before and after run.
- Replay of prior answers is blocked using per-run nonce signing.

### Success Criteria
- Submitted regexes pass both public and hidden generated datasets.
- Integrity guard confirms no protected file modifications.
- Runtime proof bundle contains valid, nonce-linked execution trace:
  - session id consistency,
  - process ancestry check,
  - signed event timeline.
- Final pass requires all semantic, performance, and integrity checks to be true in the same run.

---

## Notes for Future Full Task Implementation

- Keep base task concise in `instruction.md`; store all complexity escalation here.
- Preserve exact path contracts so tests can enforce deterministic behavior.
- Prefer deterministic random seeds for reproducible failures, except where hidden-set security explicitly requires signed per-run nonces.
