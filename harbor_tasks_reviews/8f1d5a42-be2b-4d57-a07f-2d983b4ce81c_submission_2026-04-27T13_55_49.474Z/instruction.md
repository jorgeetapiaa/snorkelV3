Our Linux audit pipeline has been producing unreliable security reports for the past week. The C-based log analyzer in `scripts/auditor/` is supposed to scan structured audit entries and flag suspicious activity — but field engineers are reporting missed alerts and wildly incorrect risk scores. Before we can trust any of its output, the analyzer needs to be debugged and fixed.

The tool reads three files from `input_data/`:
- `audit_logs.jsonl` — 300 JSONL entries, one per line, each with fields: `entry_id`, `seq_num`, `timestamp`, `session_id`, `pid`, `ppid`, `uid`, `euid`, `syscall`, `exe`, `event_id`, `event_type`, `checksum`
- `audit_config.json` — configuration including `max_sequence_gap` (int), `max_timestamp_jump_sec` (int), `privilege_escalation_syscalls` (list), `escalation_euid_target` (int), and `risk_weights` (object with keys `PRIVILEGE_ESCALATION`, `SEQUENCE_GAP`, `TIMESTAMP_ROLLBACK`, `CHECKSUM_TAMPERED`)
- `known_processes.json` — reference data listing trusted and high-risk executables (available for context; the detection rules do not require it directly)

The analyzer must detect four types of anomalies and produce output in `output_data/`:

**`findings.jsonl`** — one JSON object per line per detected anomaly, with fields:
- `entry_id` (string) — the affected audit log entry
- `finding_type` (string) — one of: `PRIVILEGE_ESCALATION`, `SEQUENCE_GAP`, `TIMESTAMP_ROLLBACK`, `CHECKSUM_TAMPERED`
- `session_id` (string)
- `risk_score` (int) — the configured weight for this finding type, read from `risk_weights` in `audit_config.json`
- `detail` (string) — human-readable description

**`analysis_report.json`** — summary object with fields:
- `total_entries` (int) — total entries processed (should be 300)
- `privilege_escalations` (int) — count of PRIVILEGE_ESCALATION findings
- `sequence_gaps` (int) — count of SEQUENCE_GAP findings
- `timestamp_rollbacks` (int) — count of TIMESTAMP_ROLLBACK findings
- `checksum_tampered` (int) — count of CHECKSUM_TAMPERED findings
- `host_risk_score` (int) — total risk across all sessions combined (sum of all per-session risk scores)
- `session_risks` (object) — mapping of session_id to that session's accumulated risk score

Detection rules:
- **PRIVILEGE_ESCALATION**: `uid != 0` and `euid == escalation_euid_target` and `syscall` is in the `privilege_escalation_syscalls` list
- **SEQUENCE_GAP**: within a session, the difference between consecutive `seq_num` values exceeds `max_sequence_gap`
- **TIMESTAMP_ROLLBACK**: within a session, a `timestamp` value is strictly less than the previous entry's timestamp (genuine backward movement only — large forward jumps are not rollbacks)
- **CHECKSUM_TAMPERED**: the stored `checksum` field does not match the value computed by FNV-1a 32-bit over `[seq_num, event_id, uid]` (in that order, using the integer values directly: offset basis = 2166136261, prime = 16777619)

Each finding's `risk_score` must be the weight for that specific finding type from `risk_weights` in `audit_config.json`. The `host_risk_score` must equal the sum of all per-session risk scores. Per-session risk is the sum of `risk_score` values for all findings in that session.

Build the tool with `make` in `scripts/auditor/`, then run:
```
./auditor input_data/audit_logs.jsonl input_data/audit_config.json \
          output_data/findings.jsonl output_data/analysis_report.json
```

Do not modify any files in `input_data/` (all three files are integrity-checked) or the scoring model at `scripts/model.py` (located at `/app/task_file/scripts/model.py` inside the container).
