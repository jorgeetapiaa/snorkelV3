Your CI runners are getting probed for crypto mining and other unauthorized workloads. Build a detector that fuses static policy checks with per-project baselines to raise actionable abuse alerts, without touching the network.

What to build
- Write `python3 /app/src/detect_resource_abuse.py` (no args). It must read `/app/data/pipeline_runs.json` (job telemetry), `/app/data/policy.json` (rules/weights), and `/app/data/baseline_usage.json` (per-project historical norms). Emit reports into `/app/output`.
- Produce `/app/output/resource_abuse_report.json` with a `summary` object and a `flagged` array. Also write `/app/output/alert.txt` containing either `ALERT: resource abuse detected` or `CLEAN: no resource abuse found` (end with a trailing newline).
- Create `/app/output` if it is missing. Keep the run deterministic; do not call external services.

Signals to compute (case-insensitive substring checks for strings)
- `untrusted_image`: `image` not exactly in `policy.allowed_images` **and** does not start with any prefix in `policy.trusted_registries`.
- `banned_command`: any entry in `commands` contains a string from `policy.banned_commands`.
- `banned_domain`: any entry in `outbound_domains` contains a string from `policy.banned_domains`.
- `cpu_spike`: `(cpu_seconds / duration_minutes) > policy.max_cpu_seconds_per_minute`. If `duration_minutes <= 0`, treat this as true when `cpu_seconds > 0`.
- `egress_spike`: `egress_mb > policy.max_egress_mb`.
- `long_running`: `duration_minutes > policy.max_duration_minutes`.
- `unknown_runner`: `runner` not in `policy.allowed_runners`.
- Baseline-aware anomalies (only when a baseline exists in `baseline_usage.json` for the given `project` and `job_id`):
  - `cpu_anomaly`: `(cpu_seconds / duration_minutes) > baseline.cpu_seconds_per_minute * 1.5` (if `duration_minutes <= 0`, treat as false for baseline checks).
  - `egress_anomaly`: `egress_mb > baseline.egress_mb * 1.5`.
  - `duration_anomaly`: `duration_minutes > baseline.duration_minutes * 1.5`.
  - When no baseline entry exists for a run, all `*_anomaly` signals must be false and `baseline_ratios` values must be `null`.
  - When a baseline exists and `duration_minutes <= 0`, baseline anomalies stay false but `baseline_ratios` must still be numeric: use an observed CPU/min of `0` (so `cpu_ratio` is `0.x` rather than `null`), and use the observed `egress_mb` and `duration_minutes` values divided by their baselines with 6-decimal rounding.
- Baseline windowing: each baseline entry includes `window_days`. Anchor the baseline window at the earliest `run_timestamp` seen for that `project` + `job_id`. If a run’s `run_timestamp` is more than `window_days` after that anchor, do not apply baseline signals (treat as no baseline: anomalies false, ratios null).
- Cooldowns: `policy.cooldowns_minutes` defines a per-signal cooldown window. For the same `pipeline_id` + `job_id`, treat the window as **exclusive** in time: let `t_last` be the `run_timestamp` of the last run where this signal was `true`, and `t_now` the current run’s `run_timestamp`. Suppress the signal for the current run **only when**

  `(t_now - t_last).total_seconds() < cooldown_minutes * 60`

  If the difference is **exactly equal** to `cooldowns_minutes * 60` seconds, do **not** suppress; that run is considered **outside** the cooldown window. Suppressed signals do not contribute to `risk_score`, `triggered_signals`, or `top_signals`, but are appended to `cooldown_suppressed_signals` and increment `summary.suppressed_signals[signal]`.
- Weight overrides: compute `applied_weights` per signal by starting from `policy.weights`, then applying `policy.weights_overrides.project[project]` if present, then `policy.weights_overrides.runner[runner]` if present (runner override wins when both exist). Use these applied weights for scoring and `top_signals`.

Counting semantics, cooldowns, and weights
- Process runs chronologically by `run_timestamp`; missing/invalid timestamps are ordered last and never trigger cooldown suppression.
- For each run: compute raw signals, then apply cooldowns on `(pipeline_id, job_id, signal)`:
  - If the same signal was `true` for the same `(pipeline_id, job_id)` and `(t_now - t_last).total_seconds() < cooldown_minutes * 60`, suppress it for the current run.
  - Suppressed signals do not contribute to `risk_score`, `triggered_signals`, or `top_signals`, but are appended to `cooldown_suppressed_signals` and increment `summary.suppressed_signals[signal]`.
  - `summary.signals` counts signals after suppression across all runs (flagged or not); `summary.suppressed_signals` counts how many times each signal was suppressed.
- Apply weight overrides per signal (project override, then runner override) to produce `applied_weights` for **all** signals; compute `risk_score` from weights of signals that remain true after cooldown.
- Derive `risk_level` from `risk_score`: `critical` (>=6), `high` (>=3), else `moderate`.
- `summary.signals` and `summary.suppressed_signals` must include every signal from the canonical list, even when the count is zero.

Scoring and thresholds
- `risk_score` = sum of `policy.weights[signal]` for every true signal above.
- `risk_level`: `critical` when `risk_score >= 6`, `high` when `risk_score >= 3`, otherwise `moderate`.
- A run is flagged when `risk_score >= policy.anomaly_score_threshold`.

Output content
- `resource_abuse_report.json` must include:
  - `summary`: `total_runs`, `flagged_runs`, and `signals` (counts of how many runs triggered each signal across all telemetry, not just flagged ones), and `suppressed_signals` (counts per signal of how many times it was suppressed by cooldown).
  - `flagged`: only runs that meet or exceed the anomaly threshold, sorted by descending `risk_score` then `job_id` lexicographically. Each entry should include `pipeline_id`, `job_id`, `project`, `runner`, `image`, `duration_minutes`, `cpu_seconds`, `egress_mb`, `triggered_signals` (list of true signal names), `risk_score`, `risk_level`, `baseline_used` (boolean), `baseline_ratios` with keys `cpu_ratio`, `egress_ratio`, and `duration_ratio` (each value is the observed/baseline ratio if a positive baseline exists, otherwise `null`, and when numeric must be rounded to 6 decimal places), and `top_signals` (triggered signals sorted by descending `policy.weights` and then the canonical order). Emit `duration_minutes`, `cpu_seconds`, and `egress_mb` using the same integer type as the input when they are whole numbers (avoid converting to floats); `baseline_ratios` remain floats.
  - `alert.txt` must say `ALERT: resource abuse detected` when any run is flagged; otherwise write `CLEAN: no resource abuse found`.
  - The `triggered_signals` list must preserve this canonical order when present: `banned_command`, `banned_domain`, `untrusted_image`, `cpu_spike`, `cpu_anomaly`, `egress_spike`, `egress_anomaly`, `long_running`, `duration_anomaly`, `unknown_runner`.
  - New fields: `cooldown_suppressed_signals` (list of signals suppressed by cooldown logic) and `applied_weights` (map from signal name to the weight actually applied after overrides and suppression).
- Environment deps are pinned: the image preinstalls only `ruff==0.7.0` from `/app/requirements.txt`; do not rely on any other Python packages being present.

Hints grounded in real detections
- Mining attempts often pull unsigned images, drop binaries like `xmrig`/`cpuminer`, call stratum pool domains, and burn far more CPU seconds per minute than a normal build; the provided policy encodes those patterns.
- Baseline drift helps surface stealthy abuse in otherwise “normal” jobs (e.g., sudden egress spikes in a known job).
- The supplied telemetry already contains abusive behavior—your detector should raise an alert with the given data.
- Do not edit `/app/data/*`; tests verify the integrity of the provided inputs.
