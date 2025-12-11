You are security engineering the VPC edge. Build a small enforcement engine that inspects provided artifacts and emits Zero-Trust controls, findings, and remediations.

Deliverables (create all of them)
- Write `/app/src/zero_trust_enforcer.py`. It runs with `python3 /app/src/zero_trust_enforcer.py` and takes no arguments.
- Inputs are provided in `/app/data`: `vpc_config.json`, `workload_identity_map.json`, `traffic_flows.log`, `runtime_events.json`, `storage_access.log`. They contain everything needed for the task.
- Produce the following files under `/app/output`:
  - `/app/output/zero_trust_controls.json`: top-level JSON array with **at least 8 controls**. Each control must include `id`, `layer`, `scope`, `description`, `enforced_by` (array), and `verification` with `method`, `signals` (non-empty array), and `frequency`. Allowed layers are `identity`, `network`, `runtime`, `data`. ID prefixes must match the layer: `ZT-ID-##`, `ZT-NET-##`, `ZT-RUN-##`, `ZT-DATA-##`. Allowed enforcement mechanisms: `service-mesh-policy`, `security-group`, `iam-condition`, `egress-gateway`, `opa-policy`, `k8s-admission-webhook`. Verification method must be one of `log-analysis`, `runtime-sensor`, `config-scan`, `packet-capture`, or `synthetic-test`. Frequency must be `per-deploy`, `per-request`, `continuous`, `hourly`, or `daily`.
  - `/app/output/findings.json`: object containing a `summary` with `total` and `by_category`, plus a `findings` array. Each finding should include `id`, `category` (`identity`, `network`, `runtime`, or `data`), `workload`, `description`, `severity`, `risk_score`, `priority` (`critical`, `high`, `medium`, or `low`), `reason`, an `evidence` array with concrete references to the input artifacts, and a `controls` array listing one or more control IDs from `zero_trust_controls.json` that mitigate the finding.
  - `/app/output/remediation.md`: concise Markdown describing actionable fixes that directly map to the findings (identity, network, runtime, and data layers).

Detection rules to implement from the supplied data
- Identity: for each workload, the canonical identity is in `workload_identity_map.json`. If a traffic flow or runtime event uses an identity that differs from the canonical one for that workload, record an identity finding.
- Network: allowed east-west paths come from `vpc_config.json:segmentation.allowed_east_west` and must match source segment, destination segment, port, and `via`. Pairs in `segmentation.blocked_pairs` are always violations. For egress flows, traffic must use the `egress.required_gateway` and the destination must be in `egress.allow_destinations`; anything else is a violation.
- Runtime: any `runtime_events.json` entry whose `event_type` is `exec_shell`, `package_install`, or `privilege_escalation` **and** `phase == "runtime"` is a runtime violation; ignore informational probes and any events where `phase != "runtime"`.
- Data access: treat resources listed in `data_boundaries.restricted_resources` or log entries with `data_classification == "restricted"` as sensitive. If a workload accesses a sensitive resource that is **not** listed in its `data_access` allow-list from `workload_identity_map.json`, record a data-layer finding. Even if allow-listed, flag a data finding when `encryption_in_transit` or `encryption_at_rest` is false.
- Data access is action-aware: allow-lists specify resources and permitted actions. If an access action is not permitted for that resource and workload, record a `restricted_data_access` finding even if the resource is present in the allow-list.

Operational constraints
- Create `/app/output` if missing. Running the enforcer multiple times should produce identical outputs.
- Deduplicate findings on the tuple `(category, workload, evidence)` before emitting results; with the supplied data this yields 14 findings total.
- Order outputs deterministically: sort findings by `(category, workload, evidence)`; remediation should list the static bullets first, then a "Findings addressed" section that lists the sorted findings in that same order. Controls can stay in a static list.
- Controls must cover all four layers (identity, network, runtime, data) and should explicitly mention the critical contexts present in the artifacts: service mesh/SPIFFE identity, egress gateway enforcement, runtime shell/privileged/package controls, and sensitive data buckets (PII/audit). Provide at least **10 controls total** with **at least 2 per layer**. Every control ID emitted must be referenced by at least one finding, and every finding must reference at least one control with the correct layer prefix.
- Evidence strings must cite the source file and context using these exact templates:
  - Identity mismatches in traffic: `traffic_flows.log: <source_identity> -> <dest>:<dest_port>`
  - Network violations: `traffic_flows.log: <source> -> <dest> via <via> (<reason>)`
    - Use these canonical reason tokens: `blocked_pair`, `not_in_allowed_matrix`, `egress_not_through_gateway`.
  - Runtime identity mismatches: `runtime_events.json: <workload> ran as <identity>`
  - Runtime policy violations: `runtime_events.json: <event_type> in <workload>`
  - Data access: `storage_access.log: <actor> -> <resource>`
- Remediation must map back to findings and include clear guidance using the same themes: legacy identity replacement with service mesh, egress gateway enforcement, tightening around PII/audit buckets, and blocking shells/execs. Remediation text must explicitly include the keywords: `legacy`, `service mesh`, `egress`, `gateway`, `pii`, `audit`, and `shell`, and reference at least one finding ID.
  - Remediation must also mention at least one affected workload name from the findings.
- Risk scoring and priority (must follow this formula):
  - Base severity score: critical=5, high=4, medium=3, low=2, info=1 (default to 2 if unknown).
  - Add +1 bonus if reason is one of `identity_mismatch`, `runtime_policy_violation`, `restricted_data_access`, or `encryption_gap`.
  - Add +1 bonus if reason is one of `blocked_pair`, `not_in_allowed_matrix`, or `egress_not_through_gateway`.
  - Runtime findings where `event_type` is `exec_shell` also receive a +1 bonus.
  - When the same runtime `event_type` repeats for the same workload, add an additional +1 bonus for repeated violations.
  - `risk_score = base + bonuses`, where bonuses are the sum of **all** applicable items above (they stack if triggered). No other hidden adjustments apply.
  - Explicit examples to remove ambiguity:
    - Identity violation (high): 4 +1 (identity_mismatch) = 5.
    - Network violation (high): 4 +1 (network reason) = 5.
    - Runtime package_install (high, first occurrence): 4 +1 (runtime_policy_violation) = 5.
    - Runtime exec_shell (high, first occurrence): 4 +1 (runtime_policy_violation) +1 (exec_shell) = 6.
    - Runtime exec_shell (high, repeat for same workload/event_type): 4 +1 (runtime_policy_violation) +1 (exec_shell) +1 (repeat) = 7.
    - Data restricted access (high, result 200): 4 +1 (restricted_data_access) = 5.
    - Data encryption_gap (high, result 200): 4 +1 (encryption_gap) = 5.
  - Priority is `critical` if score>=6, `high` if >=4, `medium` if >=3, else `low`.
- Map every violation to severity and reason explicitly:
  - Identity violations: reason `identity_mismatch`, severity `high`.
  - Network violations: reason is one of `blocked_pair`, `not_in_allowed_matrix`, or `egress_not_through_gateway`, severity `high`.
  - Runtime violations: reason `runtime_policy_violation`, severity comes from the event (`high` stays high, otherwise medium); add the extra +1 bonus for `exec_shell` events.
  - Data violations: if not allow-listed or the action is not permitted, reason `restricted_data_access`; if encryption_in_transit or encryption_at_rest is false, reason `encryption_gap`. Use severity `high` when `result == "200"`, otherwise `medium`.
- You must report every violation observable in the provided artifacts. With the supplied dataset, applying the rules above yields 14 total findings (identity: 3, network: 5, runtime: 3, data: 3); do not hard-code this number, but if the inputs are unchanged your computed summary should match that total.
- All required inputs are under `/app/data`, and everything needed is present there (no additional downloads are necessary).
- Do not modify the contents of `/app/data`; input artifacts are immutable and verified for integrity.
- Every finding must include at least one control ID in `controls`, and each control ID must exist in `zero_trust_controls.json`. Controls should match the finding’s layer/context (identity → `ZT-ID-*`, network → `ZT-NET-*`, runtime → `ZT-RUN-*`, data → `ZT-DATA-*`).
