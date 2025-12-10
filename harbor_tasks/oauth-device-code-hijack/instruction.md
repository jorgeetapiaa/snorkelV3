## Task
Investigate OAuth Device Authorization flow logs to spot a simulated attacker replaying device codes while codes rotate slowly (20-minute TTL). Use the provided artifacts only—do not reach outside `/app/environment/data`. Produce written outputs that call out suspicious device_code reuse, show evidence, and document a detection rule the SOC could automate.

## Inputs to Use
- `/app/environment/data/device_events.json` contains `rotation_policy` and an ordered list of device authorization events with timestamps, IPs, and statuses (e.g., `device_code_issued`, `user_verification`, `token_request`). The lab contains legitimate flows and simulated attacker replays.
- `/app/environment/data/slow_rotation_notes.md` summarizes why device_code TTL and user_code reuse are slower than ideal and what polling intervals are expected.

## Required Outputs (absolute paths under `/app/output`)
- `/app/output/hijack_report.md` with headings exactly: `# Summary`, `# Confirmed Hijack Indicators`, `# Evidence`, `# Recommended Actions`. The narrative must reference device codes, IPs, and the slow-rotation TTL (1200 seconds) from the input data. Call out at least the suspicious cases for `dvc_8133` and `dvc_4470`, including why they indicate replay. Explicitly include the user_code `N4KX-90PJ` from the events in your findings narrative.
- `/app/output/suspicious_codes.csv` with header `device_code,user_code,user_id,first_seen,last_seen,source_ips,flags`. Include a row for every suspected replay; ensure the rows cover `dvc_8133` and `dvc_4470` and capture their source IPs. The `flags` value for replayed codes must literally include the word `replay` and describe post-expiry and/or multi-IP behavior. For any code polled without user_verification (e.g., `dvc_4470`), the `flags` must also state `pending`, `no verification`, or `unverified`. Populate `first_seen` and `last_seen` with the earliest and latest timestamps for that device_code from the events, and populate `source_ips` with all IPs observed for token_request events for that code.
- `/app/output/detection_rule.json` as a JSON object containing `rule_id`, `description`, `rotation_assumptions`, `detections`, and `queries`. `rotation_assumptions` must include `device_code_ttl_seconds` and `polling_interval_seconds` from the input data. Each entry in `detections` must include `device_code`, `user_code`, `anomalies` (list), and `evidence` (list). `queries` should include at least one string that contains `device_code` plus either `post` or `multi` to express replay/post-expiry logic (e.g., multiple IPs per device_code or post-TTL grants).

## Quality Bar
- Ground outputs in the provided data: mention IPs like `185.199.108.153` and `66.249.73.10/11`, reference the TTL of 1200 seconds, and use device codes and user codes from the events (e.g., `N4KX-90PJ`).
- Clearly explain why `dvc_8133` and `dvc_4470` look malicious (multi-IP reuse, token grants after expiry, polling without verification).
- Keep outputs deterministic (no random IDs or timestamps) and end each file with a single trailing newline.
- Do not invent new data sources; base all findings on the provided artifacts and the slow-rotation context.
