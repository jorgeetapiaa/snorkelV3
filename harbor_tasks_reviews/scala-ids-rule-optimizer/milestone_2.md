# Milestone 2: Satisfy All Hard Constraints

Our Scala-based network intrusion detection platform has been misconfigured after a rushed deployment. The rule engine ships with 400 detection rules across 10 traffic categories (`input_data/rules.json`). Your job is to produce `output_data/rule_config.json` — a JSON array of exactly 400 objects, one per rule — that brings the system into a valid operating state.

Each object must contain: `id`, `enabled` (bool), `threshold_param` (float in [0.5, 2.0]), `priority` (unique int in [1, 400]), `routing_tier` (alpha/beta/gamma). All three routing tiers must appear at least once; `threshold_param` values must not all be identical.

The resource limits, conflict pairs, and compliance requirements are all in `input_data/`:
- `constraints.json` — CPU and memory budgets, per-category compliance minimums
- `conflicts.json` — rule pairs that cannot both be enabled simultaneously
- `groups.json` — overlap groups (enabling multiple rules from the same group yields diminishing returns)

Do not modify any input files or `scripts/model.py`.

**Acceptance criteria (all M1 criteria, plus):**
- Total CPU cost of enabled rules ≤ `constraints.cpu_budget`
- Total memory cost of enabled rules ≤ `constraints.mem_budget`
- No conflict pair has both rules enabled
- Per-category compliance minimums are met: for each category in `constraints.compliance_minimums`, at least that many compliance-flagged rules from that category must be enabled
