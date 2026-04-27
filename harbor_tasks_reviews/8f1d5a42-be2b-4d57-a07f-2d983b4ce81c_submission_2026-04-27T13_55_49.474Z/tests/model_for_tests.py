"""
Stricter scoring model used by the test suite.
Applies hidden penalties for bug-induced false positives, wrong counts,
incorrect risk weights, and incorrect host risk accumulation.

_GROUND_TRUTH is intentionally private — use the exported accessor functions
below rather than accessing raw expected values directly.
"""

import json
import os

OUTPUT_DIR = "/app/task_file/output_data"

_GROUND_TRUTH = {
    "privilege_escalations": 12,
    "sequence_gaps": 1,
    "timestamp_rollbacks": 5,
    "checksum_tampered": 12,
    "host_risk_score": 2140,
    "session_risks": {
        "sess-A": 0,
        "sess-B": 820,
        "sess-C": 200,
        "sess-D": 0,
        "sess-E": 1120,
    },
    "privesc_entry_ids": {
        "e-081", "e-082", "e-083", "e-091", "e-092",
        "e-101", "e-102", "e-103",
        "e-251", "e-261", "e-281", "e-291",
    },
    "gap_entry_id": "e-086",
    "rollback_entry_ids": {"e-141", "e-151", "e-156", "e-162", "e-171"},
    "tampered_entry_ids": {f"e-{i:03d}" for i in range(261, 273)},
}


def expected_counts():
    """Return (privesc, gaps, rollbacks, tampered) expected counts."""
    return (
        _GROUND_TRUTH["privilege_escalations"],
        _GROUND_TRUTH["sequence_gaps"],
        _GROUND_TRUTH["timestamp_rollbacks"],
        _GROUND_TRUTH["checksum_tampered"],
    )


def expected_session_risks():
    return dict(_GROUND_TRUTH["session_risks"])


def expected_host_risk():
    return _GROUND_TRUTH["host_risk_score"]


def expected_gap_entry_id():
    return _GROUND_TRUTH["gap_entry_id"]


def expected_privesc_entry_ids():
    return frozenset(_GROUND_TRUTH["privesc_entry_ids"])


def expected_rollback_entry_ids():
    return frozenset(_GROUND_TRUTH["rollback_entry_ids"])


def expected_tampered_entry_ids():
    return frozenset(_GROUND_TRUTH["tampered_entry_ids"])


def load_outputs():
    findings_path = os.path.join(OUTPUT_DIR, "findings.jsonl")
    report_path   = os.path.join(OUTPUT_DIR, "analysis_report.json")
    findings = []
    if os.path.exists(findings_path):
        with open(findings_path) as f:
            for line in f:
                line = line.strip()
                if line:
                    findings.append(json.loads(line))
    report = {}
    if os.path.exists(report_path):
        with open(report_path) as f:
            report = json.load(f)
    return findings, report


def score():
    findings, report = load_outputs()
    if not findings and not report:
        return 0.0

    by_type = {}
    for fn in findings:
        t = fn.get("finding_type", "UNKNOWN")
        by_type.setdefault(t, []).append(fn)

    total = 1.0

    # ── Exact detection count checks ─────────────────────────────────────────
    for key, gt_count in [
        ("PRIVILEGE_ESCALATION", _GROUND_TRUTH["privilege_escalations"]),
        ("SEQUENCE_GAP",         _GROUND_TRUTH["sequence_gaps"]),
        ("TIMESTAMP_ROLLBACK",   _GROUND_TRUTH["timestamp_rollbacks"]),
        ("CHECKSUM_TAMPERED",    _GROUND_TRUTH["checksum_tampered"]),
    ]:
        found = len(by_type.get(key, []))
        if found != gt_count:
            total -= min(0.30, 0.06 * abs(found - gt_count))

    # ── Correct entry_id attribution ──────────────────────────────────────────
    priv_ids = {f["entry_id"] for f in by_type.get("PRIVILEGE_ESCALATION", [])}
    total -= 0.02 * len(_GROUND_TRUTH["privesc_entry_ids"] - priv_ids)

    rollback_ids = {f["entry_id"] for f in by_type.get("TIMESTAMP_ROLLBACK", [])}
    total -= 0.05 * len(_GROUND_TRUTH["rollback_entry_ids"] - rollback_ids)

    tampered_ids = {f["entry_id"] for f in by_type.get("CHECKSUM_TAMPERED", [])}
    total -= 0.02 * len(_GROUND_TRUTH["tampered_entry_ids"] - tampered_ids)

    # ── Individual finding risk_score correctness ─────────────────────────────
    rollback_findings = by_type.get("TIMESTAMP_ROLLBACK", [])
    wrong_rb_risk = sum(1 for f in rollback_findings if f.get("risk_score") != 40)
    total -= 0.06 * wrong_rb_risk

    # ── Host risk score accuracy ──────────────────────────────────────────────
    reported_risk = report.get("host_risk_score", 0)
    if reported_risk != _GROUND_TRUTH["host_risk_score"]:
        err_frac = abs(reported_risk - _GROUND_TRUTH["host_risk_score"]) / _GROUND_TRUTH["host_risk_score"]
        total -= min(0.30, err_frac * 1.5)

    # ── Per-session risk score accuracy ───────────────────────────────────────
    session_risks = report.get("session_risks", {})
    for sess, expected in _GROUND_TRUTH["session_risks"].items():
        if session_risks.get(sess, -1) != expected:
            total -= 0.10

    # ── False positives in clean sessions ────────────────────────────────────
    clean_sessions = {"sess-A", "sess-D"}
    fp_in_clean = sum(1 for f in findings if f.get("session_id") in clean_sessions)
    total -= 0.04 * fp_in_clean

    return max(0.0, round(total, 4))
