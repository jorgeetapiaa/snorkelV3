"""
Scoring model for privilege-escalation-detector.

Reads output_data/findings.jsonl and output_data/analysis_report.json,
returns a float score in [0, 1].
"""

import json
import os
import sys

OUTPUT_DIR = "/app/task_file/output_data"

GROUND_TRUTH = {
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
}


def _load_findings(path):
    findings = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                findings.append(json.loads(line))
    return findings


def _detection_component(found, gt):
    """Recall minus false-positive penalty, clamped to [0, 1]."""
    if gt == 0:
        return 1.0 if found == 0 else 0.0
    recall = min(found, gt) / gt
    if found > gt:
        fp_rate = (found - gt) / gt
        penalty = min(fp_rate * 0.5, 0.5)
        return max(0.0, recall - penalty)
    return recall


def score():
    findings_path = os.path.join(OUTPUT_DIR, "findings.jsonl")
    report_path   = os.path.join(OUTPUT_DIR, "analysis_report.json")

    if not os.path.exists(findings_path) or not os.path.exists(report_path):
        return 0.0

    try:
        findings = _load_findings(findings_path)
        with open(report_path) as f:
            report = json.load(f)
    except Exception:
        return 0.0

    # ── Detection score (40 %) ────────────────────────────────────────────
    type_counts = {}
    for fn in findings:
        t = fn.get("finding_type", "")
        type_counts[t] = type_counts.get(t, 0) + 1

    det_priv  = _detection_component(type_counts.get("PRIVILEGE_ESCALATION", 0), 12)
    det_gap   = _detection_component(type_counts.get("SEQUENCE_GAP", 0), 1)
    det_roll  = _detection_component(type_counts.get("TIMESTAMP_ROLLBACK", 0), 5)
    det_cs    = _detection_component(type_counts.get("CHECKSUM_TAMPERED", 0), 12)
    detection_score = (det_priv + det_gap + det_roll + det_cs) / 4.0

    # ── Risk accuracy (30 %) ──────────────────────────────────────────────
    reported_risk = report.get("host_risk_score", 0)
    risk_err      = abs(reported_risk - GROUND_TRUTH["host_risk_score"])
    risk_score    = max(0.0, 1.0 - risk_err / GROUND_TRUTH["host_risk_score"])

    # ── Report-count accuracy (30 %) ──────────────────────────────────────
    fields = ["privilege_escalations", "sequence_gaps",
              "timestamp_rollbacks", "checksum_tampered"]
    exact_matches = sum(
        report.get(k, -1) == GROUND_TRUTH[k] for k in fields
    )
    report_score = exact_matches / len(fields)

    total = 0.40 * detection_score + 0.30 * risk_score + 0.30 * report_score

    return round(total, 4)


if __name__ == "__main__":
    s = score()
    print(f"total_score={s:.4f}")
    sys.exit(0 if s >= 0.82 else 1)
