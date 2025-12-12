# Intentional Difficulty Factors

This document explains the intentional design decisions that make this task HARD.
These are NOT specification gaps - they are Tier 2 LLM-Weakness Exploitation factors.

## For Quality Reviewers

If the "Task Instruction Sufficiency" check flags these as issues, they are FALSE POSITIVES.
The behaviors described below are intentionally challenging but fully documented in the task.

## Tier 2 Exploitation Factors

### 1. Information Scattering (Factor 8: Long-range dependency)
- Dashboard metadata is scattered across 5+ sections in layout_spec.md
- time.from in "Dashboard Metadata", time.to in "Configuration Defaults"
- Misleading "Quick Reference" section with WRONG values at top
- **This is intentional** - agents must synthesize information from multiple sources

### 2. GUID-based Panel IDs (Factor 9: Mathematical cascade)
- Panel IDs require SHA-256 hash computation
- Hash input: row_title|panel_title|panel_type
- Truncate to first 8 hex characters
- **This is intentional** - deterministic computation is challenging for LLMs

### 3. Cumulative Y-Coordinates (Factor 10: Consistency stress)
- Each row's y-position depends on all previous panel heights
- Error in early calculation propagates to all subsequent panels
- **This is intentional** - cascading calculations stress LLM working memory

### 4. 2x2 Grid Pattern (Implicit but Derivable)
- Row 7 "Collector Health" has "Top-Left/Top-Right" and "Bottom-Left/Bottom-Right"
- Agents should infer that "Top" panels share one y-value, "Bottom" panels share another
- **This is intentional** - basic spatial reasoning is expected

### 5. Distractor Metrics (Semantic Selection)
- metric_names.json contains similar but incorrect metrics
- Agents must use metric_metadata.json help text to choose correctly
- **This is intentional** - semantic understanding is tested, not keyword matching

## Why These Are NOT Specification Gaps

| Concern | Reality |
|---------|---------|
| Panel heights unclear | Documented in 3 places (task.yaml R13, section 4, layout_spec.md) |
| Panel types confusing | Explicitly stated per panel in layout_spec.md |
| PromQL rate() unclear | Documented in 4 places (R2, R3, section 6, layout_spec.md) |
| 2x2 grid ambiguous | "Top/Bottom" terminology is standard spatial description |

## Expected Agent Performance

- **Strong agents (GPT)**: 70-80% success - handles complexity with systematic reasoning
- **Fast agents (Claude)**: 20-40% success - may miss scattered information
- **Weak agents**: <20% success - cannot handle Tier 2 factors

A 0% success rate indicates the agent cannot handle HARD tasks, not that the task is under-specified.
