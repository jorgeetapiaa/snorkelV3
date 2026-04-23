# Java Service Health-Check Optimizer

## Context

You are operating inside a Docker container with Java 17 and Python 3 installed.

A microservices cluster runs **280 services** organized into 35 service groups (8 services per group).
Each service requires a health-check policy specifying how frequently to probe it, how long to wait for a response, how many consecutive failures trigger a restart, and what monitoring priority tier to assign.

Your goal is to produce an optimized health-check plan that maximizes detection speed, minimizes spurious restarts, and ensures adequate monitoring coverage — all within hard resource constraints.

## Input Data

All input files are in `/app/task_file/input_data/`.

### `services.jsonl`

One JSON object per line, 280 total. Fields:

| Field                       | Type    | Description                                               |
|-----------------------------|---------|-----------------------------------------------------------|
| `service_id`                | string  | Unique identifier, e.g. `"svc_001"`                      |
| `group_id`                  | string  | Service group, e.g. `"grp_01"`                           |
| `avg_response_time_ms`      | float   | Average health-endpoint response time (milliseconds)      |
| `failure_rate_percent`      | float   | Historical failure rate (%)                               |
| `is_mission_critical`       | bool    | Whether the service is mission-critical                   |
| `traffic_volume_rps`        | float   | Inbound traffic (requests/second)                         |
| `restart_cost_score`        | float   | Cost of a spurious restart (1–10, higher = more costly)   |
| `downstream_services_count` | int     | Number of downstream services that depend on this service |

### `cluster_config.json`

Cluster-wide hard constraints:

| Field                      | Value | Description                                                  |
|----------------------------|-------|--------------------------------------------------------------|
| `max_check_rps`            | 28.0  | Maximum total check requests per second (sum of 1/interval)  |
| `max_critical_class_count` | 90    | Maximum services with `health_class = "critical"`            |
| `valid_health_classes`     | list  | `["critical", "important", "normal", "best_effort"]`         |
| `min_check_interval_sec`   | 5     | Minimum allowed check interval                               |
| `max_check_interval_sec`   | 300   | Maximum allowed check interval                               |
| `min_check_timeout_sec`    | 1     | Minimum allowed check timeout                                |
| `max_check_timeout_sec`    | 60    | Maximum allowed check timeout                                |
| `min_failure_threshold`    | 1     | Minimum failure count before restart                         |
| `max_failure_threshold`    | 10    | Maximum failure count before restart                         |

### `sla_config.json`

Advisory SLA targets (not hard constraints, but optimizing toward these improves your score):

```json
{
  "critical_max_interval_sec": 30,
  "important_max_interval_sec": 60,
  "critical_min_failure_threshold": 2,
  "min_timeout_response_ratio": 1.15
}
```

## Required Outputs

Write all outputs to `/app/task_file/output_data/`.

### `health_check_plan.jsonl`

One JSON object per line, **exactly 280 entries** (one per service, no duplicates). Each object must have **exactly** these fields:

| Field                | Type   | Description                                                    |
|----------------------|--------|----------------------------------------------------------------|
| `service_id`         | string | Must match a service from `services.jsonl`                     |
| `check_interval_sec` | int    | Seconds between health checks; must be in `[5, 300]`           |
| `check_timeout_sec`  | int    | Seconds to wait for a response; must be in `[1, 60]`           |
| `failure_threshold`  | int    | Consecutive failures before restart; must be in `[1, 10]`      |
| `health_class`       | string | One of `"critical"`, `"important"`, `"normal"`, `"best_effort"` |

Do not include any additional fields.

### `cluster_summary.json`

A single JSON object summarizing the plan. Required fields:

```json
{
  "total_services": 280,
  "critical_class_count": <int>,
  "important_class_count": <int>,
  "normal_class_count": <int>,
  "best_effort_class_count": <int>,
  "total_check_rps": <float>,
  "avg_check_interval_sec": <float>
}
```

## Scoring

The scoring model is visible at `/app/task_file/scripts/model.py`. It evaluates four dimensions (weights in parentheses):

### 1. Detection Speed Score (weight 0.40)

Measures how quickly failures are detected, weighted by service importance. Service importance is a composite of mission-criticality, traffic volume, and downstream dependency count.

The detection speed factor per service depends on `check_interval_sec`:
- ≤ 10 s → 1.00 (maximum — failures detected within one check cycle)
- ≤ 20 s → 0.85
- ≤ 30 s → 0.68
- ≤ 60 s → 0.45
- ≤ 120 s → 0.25
- > 120 s → 0.10

**Note:** The raw average detection score is normalized against a calibration baseline. Achieving a high score on this dimension requires careful allocation of check intervals — consider how the budget constraint (max_check_rps = 28.0) interacts with your interval choices across all 280 services.

### 2. Timeout Fitness Score (weight 0.25)

Measures how well `check_timeout_sec` fits the service's average response time. The ideal timeout is **1.2× to 3.0×** the average response time (in seconds):
- timeout / avg_response_sec < 1.0 → 0.00 (timeout below average response, guaranteed spurious failures)
- ratio < 1.15 → 0.25 (too tight)
- ratio < 1.20 → 0.55 (marginal)
- ratio in [1.20, 3.00] → 1.00 (ideal)
- ratio in (3.00, 8.00] → 0.80 (acceptable but loose)
- ratio > 8.00 → 0.55 (too loose for fast services)

**Note:** Because `check_timeout_sec` is an integer with a minimum of 1 second, very fast services (avg response < 333 ms) will always have a ratio > 3.0 and score at most 0.80.

### 3. Reliability Score (weight 0.20)

Measures false-restart prevention. Determined by two sub-components:
- **Class quality** (65% weight): `"critical"` > `"important"` > `"normal"` > `"best_effort"`. Higher monitoring class provides better reliability signal.
- **Threshold adequacy** (35% weight): Higher `failure_threshold` prevents false restarts from transient blips, especially for services with high `restart_cost_score`.

### 4. Coverage Score (weight 0.15)

The fraction of `is_mission_critical = true` services whose `health_class` is `"critical"` or `"important"`.

A score of 1.0 requires that **all** mission-critical services receive `"critical"` or `"important"` monitoring.

## Hard Constraints

Your plan is automatically rejected (score = 0) if any of the following are violated:

1. Any `service_id` not present in `services.jsonl`
2. Any field value outside the allowed range or of wrong type
3. `health_class` not in `["critical", "important", "normal", "best_effort"]`
4. Total check RPS > `max_check_rps × 1.02` (= 28.56)
5. Count of `health_class = "critical"` services > 90
6. Missing or duplicate `service_id` entries (must have exactly 280, one per service)
7. **All `is_mission_critical = true` services must have `health_class` of `"critical"` or `"important"`.** Assigning any mission-critical service to `"normal"` or `"best_effort"` violates this requirement and the test will fail.

## Scoring Thresholds

The final score is subject to:
- A global scaling factor applied to the base score
- Additional penalties if:
  - The check budget is severely under-utilized (total RPS < 40% of budget) — multiplier 0.73
  - More than 20% of mission-critical services lack adequate monitoring coverage — multiplier 0.75
  - More than 20% of services have `check_timeout_sec` strictly below their average response time in seconds — **fatal multiplier 0.0** (this configuration causes constant spurious failures)

The final adjusted score must reach **≥ 0.72** to pass.

## Implementation

Your solution runs as `/solution/solve.sh`. It may invoke any language available in the container (Java 17, Python 3). Write your outputs to `/app/task_file/output_data/` before the script exits.

Do **not** modify any files in `/app/task_file/scripts/` or `/app/task_file/input_data/`.

## Quick-start

```bash
# Read the services
python3 -c "
import json
services = [json.loads(l) for l in open('/app/task_file/input_data/services.jsonl')]
print(f'Services: {len(services)}')
print(services[0])
"

# Read cluster config
cat /app/task_file/input_data/cluster_config.json

# Check your score after generating outputs
python3 /app/task_file/scripts/model.py /app/task_file/input_data /app/task_file/output_data
```
