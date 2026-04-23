# Milestone 3: Achieve High Detection and False-Failure Control Scores

Our Scala-based network intrusion detection platform has been misconfigured after a rushed deployment. The rule engine ships with 400 detection rules across 10 traffic categories (`input_data/rules.json`). Your job is to produce `output_data/rule_config.json` — a JSON array of exactly 400 objects, one per rule — that brings the system into a healthy, high-quality operating state.

Each object must contain: `id`, `enabled` (bool), `threshold_param` (float in [0.5, 2.0]), `priority` (unique int in [1, 400]), `routing_tier` (alpha/beta/gamma). All three routing tiers must appear at least once; `threshold_param` values must not all be identical.

The resource limits, conflict pairs, compliance requirements, and simulation workload are all in `input_data/`. The scoring model at `scripts/model.py` evaluates your configuration — **study it carefully**. The false-failure suppression formula, scoring sub-weights, and per-rule sensitivity logic all significantly affect your total score. The test suite applies stricter internal thresholds on top of model.py.

Do not modify any input files or `scripts/model.py`.

**Acceptance criteria (all M1 and M2 criteria, plus):**
- At least 20 rules are enabled (near-empty configurations score 0)
- `total_score`, `detection_score`, and `compliance_score` each meet the internal quality thresholds evaluated by the test suite
- `threshold_param` values reflect genuine per-rule tuning: at least 100 distinct values across all 400 entries, and enabled rules must each have a diverse, data-driven `threshold_param` (see `scripts/model.py` for the per-rule noise-adjusted minimum formula)
- All three routing tiers are used in the output
