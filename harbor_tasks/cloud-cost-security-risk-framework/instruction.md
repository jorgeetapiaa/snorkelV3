````markdown
# Cloud Cost Security Risk Framework — Map cost anomalies to security anomalies

You are acting as a cloud security + FinOps engineer. The company already detects **cost anomalies** and raises **security alerts**, but they are siloed. Build one deterministic mapper that ties the two together, scores risk, and produces explainable JSON + Markdown outputs.

Work inside the containerized repo at `/app`: read inputs from `/app/data`, put your runnable entrypoint at `/app/src/cost_security_mapper.py`, and write final outputs only to `/app/output`.

---

## Objective

Implement a repeatable framework that:

1. Correlates each cost anomaly with nearby security findings and IAM risks.
2. Scores every anomaly (0–100) and assigns a risk level based on cost impact, environment sensitivity, security evidence, and IAM risk.
3. Emits a machine-readable map at `/app/output/cost_security_map.json`.
4. Produces a human-readable report at `/app/output/cost_security_report.md`.

The process must be deterministic and idempotent: same inputs → same outputs every run.

---

## Environment

- Linux container, repo mounted at `/app`.
- Inputs are under `/app/data`.
- Your entrypoint must be runnable with `python3 /app/src/cost_security_mapper.py`.
- Outputs live only at `/app/output/cost_security_map.json` and `/app/output/cost_security_report.md`.
- Assume no external network access.

---

## Input Artifacts (in `/app/data`)

1) **/app/data/cost_anomalies.json** — JSON array of anomalies, e.g.:

```json
{
  "anomaly_id": "CA-001",
  "timestamp": "2025-09-01T12:00:00Z",
  "account_id": "111111111111",
  "project": "payments-prod",
  "service": "AmazonEC2",
  "region": "us-east-1",
  "current_cost": 1234.56,
  "baseline_cost": 345.67,
  "pct_change": 257.1,
  "direction": "increase",
  "anomaly_type": "sustained_spike"
}
```

2) **/app/data/security_findings.json** — JSON array with `finding_id`, `timestamp`, `account_id`, `resource_id`, `region`, `service`, `category`, `severity`, `title`, `source`.

3) **/app/data/asset_inventory.json** — resource inventory with `account_id`, `project`, `environment`, and tags such as `data_classification` and `business_criticality`.

4) **/app/data/cost_timeseries.csv** — historical cost slices (timestamp, account, project, service, region, cost) for context and pattern spotting.

5) **/app/data/iam_risks.json** — IAM risk events with `risk_id`, `timestamp`, `account_id`, `principal`, `risk_type`, `detail`.

---

## Deterministic Correlation Blueprint

1. **Security findings window:** link findings where `account_id` and `region` match and `timestamp` is within `[anomaly_timestamp - 6h, anomaly_timestamp + 6h]`. Sort linked findings by timestamp (oldest first).
2. **IAM risks window:** link IAM risks where `account_id` matches and `timestamp` is within `[anomaly_timestamp - 12h, anomaly_timestamp + 1h]`. Sort by timestamp.
3. **Asset enrichment:** pick the asset whose `account_id` + `project` match the anomaly. If multiple match, choose the one with the highest sensitivity by sorting on environment weight, data classification weight, business criticality weight, then `resource_id` (lexicographically).
4. **Scoring model (deterministic):**
   - `cost_score = min(25, abs(pct_change) * 0.2) + min(25, current_cost / 80)`
   - `environment_score = min(25, env_weight + data_class_weight + criticality_weight)` using:
     - env_weight: prod=18, staging=12, dev=6, sandbox=2, unknown=8
     - data_class_weight: restricted=12, sensitive=9, internal=5, public/unknown=0
     - business_criticality_weight: high=8, medium=5, low=2, unknown=0
   - `security_score = min(40, sum(severity_weight + category_bonus for linked findings))` with severity weights {CRITICAL:35, HIGH:25, MEDIUM:15, LOW:8, INFORMATIONAL:4, default/unknown:6} and category bonus {data_access:8, iam:6, network:5, runtime:5, configuration:3, other:3}.
   - `iam_score = min(20, sum(iam_weight per linked risk))` with iam weights {privilege_escalation_path:15, excessive_permissions:12, anomalous_access_pattern:10, unused_access_keys:6, default/unknown:8}.
   - `component_scores`: expose rounded cost/environment/security/iam components in the JSON using standard `round(value, 2)` (two decimal places, no truncation).
   - `risk_score = round(min(100, cost_score + environment_score + security_score + iam_score))`.
   - `risk_level`: CRITICAL >=85, HIGH >=65, MEDIUM >=40, else LOW.
   - `drivers`: array of `security_signal`, `iam_signal`, `environment_signal`, `cost_signal` ordered by strength; `primary_driver` is the first entry with tie-break priority `security > iam > environment > cost` when numeric values are equal.
   - `generated_at`: ISO 8601 timestamp set to the latest (`max`) anomaly timestamp, keep the trailing `Z`.
5. **Narrative fields:** each anomaly needs a 1–3 sentence `hypothesis` plus at least **two** actionable `recommended_controls` (e.g., remediate linked findings, tighten IAM for risky principals, enforce prod guardrails, enable anomaly alerts).

---

## Required Outputs

### `/app/output/cost_security_map.json`

Top-level keys:
- `generated_at` (UTC ISO 8601, trailing `Z`, per rule above)
- `framework_version` set to `"v1"`
- `anomalies_analyzed` (count of anomalies ingested)
- `linked_anomaly_mappings` (array with one entry per anomaly, preserving input order)

Each mapping entry must include:
- `anomaly_id`, `account_id`, `project`, `region`, `service`, `anomaly_timestamp`, `pct_change`, `direction`
- `environment` and `data_classification` (or `null` if not resolved)
- `linked_security_events` (sorted, possibly empty) with `finding_id`, `timestamp`, `severity`, `category`, `service`, `source`
- `linked_iam_risks` (sorted, possibly empty) with `risk_id`, `timestamp`, `risk_type`, `principal`
- `risk_score` (0–100) and `risk_level` (LOW/MEDIUM/HIGH/CRITICAL)
- `component_scores` (cost/environment/security/iam, rounded), `drivers` (ordered list), `primary_driver`, `hypothesis`, `recommended_controls` (array of short, deduplicated actions)

Every anomaly in `cost_anomalies.json` must appear exactly once.

### `/app/output/cost_security_report.md`

Must start with:

```
# Cloud Cost Security Risk Framework — Results
```

Then include `##` sections for:
1. Overview
2. Methodology (list the five input files, the ±6h and -12h/+1h windows, and the scoring model above)
3. Summary of Findings (total anomalies, counts by risk level in the canonical order `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, plus notable patterns and service/region breakdowns)
4. High-Risk Anomalies (table or bullets for CRITICAL/HIGH with id/account/project/region/service/risk score + key evidence)
5. Medium and Low-Risk Anomalies (table or bullets listing id/level/service/region/primary driver; call out cost-only vs weak-signal cases)
6. Recommended Controls and Next Steps (concrete, security + cost aligned)
7. Limitations and Assumptions (data gaps, assumptions, future improvements)

The report must align with the JSON (counts and listed anomalies must match).

---

## Non-Functional Requirements

- Deterministic and idempotent: repeated runs overwrite outputs with identical content for the same inputs.
- For any derived list or summary (risk levels, anomaly tables, evidence lists), use an explicit, stable ordering; for risk levels, always order as `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`.
- Use only the provided data; no external calls or randomness.
- Keep outputs easy to read (pretty JSON, concise Markdown), and ensure all required fields are present.
