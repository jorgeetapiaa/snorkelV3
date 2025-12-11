# prometheus-alert-analysis

## Task Overview

An SRE consultant task to analyze 7 days of Prometheus alert firing history,
correlate alerts with documented incidents, and classify each alert as:
- **SIGNAL**: High-value alerts (coverage >= 80%, false positive rate <= 20%)
- **NOISE**: Low-value alerts that should be removed
- **NEEDS_TUNING**: Alerts with potential but need threshold adjustments
- **ORPHAN**: Alerts for decommissioned services

## Difficulty

**HARD** - This task requires:
- Temporal correlation over 7 days of data
- Multiple classification categories with specific criteria
- Pattern detection (flapping, leading/lagging indicators)
- Statistical calculations (coverage rate, false positive rate)
- Redundancy detection between alerts

## Input Files

| File | Format | Description |
|------|--------|-------------|
| `/app/data/alert_rules.yaml` | Prometheus YAML | 31 alerting rules |
| `/app/data/firing_history.jsonl` | JSONL | ~1273 firing events over 7 days |
| `/app/data/incidents.json` | JSON | 12 documented incidents |
| `/app/data/service_catalog.yaml` | YAML | 18 services (15 active, 3 decommissioned) |

## Output Files

| File | Description |
|------|-------------|
| `/app/output/alert_classification.json` | Classification for every alert |
| `/app/output/coverage_matrix.json` | Which alerts covered which incidents |
| `/app/output/summary.json` | Aggregate statistics |

## Key Rules

The task implements 19 rules (R1-R19) for analysis:

### Classification Rules (R1-R5)
- R1: Every alert must have exactly one classification
- R2: Alerts for decommissioned services are ORPHAN
- R3: **Edge case**: `legacy-payments` has status: active despite "legacy" name - NOT an orphan
- R4: SIGNAL requires coverage >= 80% AND false_positive_rate <= 20%
- R5: NEEDS_TUNING for borderline alerts

### Temporal Correlation (R6-R8)
- R6: Alert covers incident if it fires within [-300s, +60s] of incident start
- R7: Alerts firing >60s after incident start don't count toward coverage
- R8: Timing classification: BEFORE, DURING, or AFTER

### Pattern Detection (R9-R11)
- R9: FLAPPING if >= 10 firings in any 60-minute window
- R10: TIME_BASED if >= 70% of false positives in same 4-hour window
- R11: LEADING if >= 80% of covered incidents have lead_time > 60s

### Redundancy (R12-R13)
- R12: Alerts are redundant if they co-fire within 120s for >= 80% of firings
- R13: Primary alert is the one with higher coverage rate

### Calculations (R14-R16)
- R14: coverage_rate = incidents_covered / total_incidents_for_service
- R15: false_positive_rate = (firing_count - true_positives) / firing_count
- R16: Each incident counted at most once per alert

## Running the Solution

```bash
# Build Docker image
docker build -t prometheus-alert-analysis .

# Run solution
docker run --rm prometheus-alert-analysis python3 /app/solution.py

# Run tests
docker run --rm prometheus-alert-analysis /app/run-tests.sh
```

## Expected Results

- 31 alerts analyzed
- 12 incidents in coverage matrix
- 4 orphan alerts (deprecated-api, legacy-service x2, old-worker)
- legacy-payments alert should NOT be classified as ORPHAN

## Author

Anthony Palermo (apalermo@snorkel.ai)
