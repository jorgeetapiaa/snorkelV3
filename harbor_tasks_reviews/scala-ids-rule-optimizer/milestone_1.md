# Milestone 1: Produce a Structurally Valid Rule Configuration

Our Scala-based network intrusion detection platform has been misconfigured after a rushed deployment. The rule engine ships with 400 detection rules across 10 traffic categories (`input_data/rules.json`). Your job is to produce `output_data/rule_config.json` — a JSON array of exactly 400 objects, one per rule.

Each object must contain:
- `id` — matching a rule id from `rules.json`
- `enabled` — boolean
- `threshold_param` — float in [0.5, 2.0]
- `priority` — unique integer in [1, 400]; all 400 values must be distinct
- `routing_tier` — one of: `alpha`, `beta`, `gamma`

All three routing tiers must appear at least once across the 400 entries, and `threshold_param` values must not all be identical.

Do not modify any input files or `scripts/model.py`.

**Acceptance criteria:**
- `output_data/rule_config.json` exists and is a valid JSON array of 400 entries
- Each entry has the correct schema with all required fields and valid types/ranges
- All 400 rule IDs from `rules.json` appear exactly once
- All three routing tiers are present; `threshold_param` values are not all identical
- Input files in `input_data/` are unmodified
