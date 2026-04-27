"""
Test suite for privilege-escalation-detector.
Tests are ordered from structural (schema) to semantic (exact values).
"""

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from model_for_tests import (
    load_outputs, score,
    expected_counts, expected_session_risks, expected_host_risk,
    expected_gap_entry_id,
    expected_privesc_entry_ids, expected_rollback_entry_ids, expected_tampered_entry_ids,
)

INPUT_DIR  = "/app/task_file/input_data"
OUTPUT_DIR = "/app/task_file/output_data"

FINDINGS_PATH = os.path.join(OUTPUT_DIR, "findings.jsonl")
REPORT_PATH   = os.path.join(OUTPUT_DIR, "analysis_report.json")

REQUIRED_FINDING_FIELDS  = {"entry_id", "finding_type", "session_id", "risk_score", "detail"}
REQUIRED_REPORT_FIELDS   = {"total_entries", "privilege_escalations", "sequence_gaps",
                             "timestamp_rollbacks", "checksum_tampered",
                             "host_risk_score", "session_risks"}
VALID_FINDING_TYPES      = {"PRIVILEGE_ESCALATION", "SEQUENCE_GAP",
                             "TIMESTAMP_ROLLBACK", "CHECKSUM_TAMPERED"}

# Expected risk_score per finding type (from audit_config.json risk_weights)
EXPECTED_RISK_SCORES = {
    "PRIVILEGE_ESCALATION": 100,
    "SEQUENCE_GAP":          20,
    "TIMESTAMP_ROLLBACK":    40,
    "CHECKSUM_TAMPERED":     60,
}

INPUT_HASHES = {
    "audit_logs.jsonl":     "3bfc2d84144486abc57f5fcb48086687c92b9513a440f27014d455795b9a3577",
    "audit_config.json":    "60461934a09091e9d87e974aba4e688f8b4cd995c609f552e37660f4f1f505fa",
    "known_processes.json": "bdc5fbdbdbd29bccaa26f8d5c25ca83b035dcf2bbcd7929b951f68845861faad",
}



# ── Input integrity ───────────────────────────────────────────────────────────

def test_input_files_unchanged():
    """Input data files must not be modified during the task."""
    for fname, expected in INPUT_HASHES.items():
        path = os.path.join(INPUT_DIR, fname)
        actual = hashlib.sha256(open(path, "rb").read()).hexdigest()
        assert actual == expected, f"{fname} has been modified (checksum mismatch)"


# ── Structural / schema tests ─────────────────────────────────────────────────

def test_output_files_exist():
    assert os.path.exists(FINDINGS_PATH), "findings.jsonl not found in output_data/"
    assert os.path.exists(REPORT_PATH),   "analysis_report.json not found in output_data/"


def test_c_binary_compiled():
    """The auditor must be a compiled ELF executable, not a stub or script."""
    binary = "/app/task_file/scripts/auditor/auditor"
    assert os.path.exists(binary), \
        "auditor binary not found — run 'make -C scripts/auditor/'"
    with open(binary, "rb") as fh:
        magic = fh.read(4)
    assert magic == b"\x7fELF", \
        "auditor is not a valid ELF binary — it must be compiled from C source"


def test_findings_schema():
    """Every line in findings.jsonl must be valid JSON with all required fields."""
    findings, _ = load_outputs()
    assert len(findings) > 0, "findings.jsonl is empty"
    for i, f in enumerate(findings):
        missing = REQUIRED_FINDING_FIELDS - f.keys()
        assert not missing, f"Finding #{i} missing fields: {missing}"
        assert f["finding_type"] in VALID_FINDING_TYPES, \
            f"Unknown finding_type '{f['finding_type']}' in finding #{i}"
        assert isinstance(f["risk_score"], (int, float)), \
            f"risk_score must be numeric in finding #{i}"
        assert isinstance(f["detail"], str) and len(f["detail"]) > 0, \
            f"detail must be a non-empty string in finding #{i}"


def test_analysis_report_schema():
    """analysis_report.json must contain all required top-level fields."""
    _, report = load_outputs()
    missing = REQUIRED_REPORT_FIELDS - report.keys()
    assert not missing, f"analysis_report.json missing fields: {missing}"
    assert isinstance(report["session_risks"], dict), \
        "session_risks must be a JSON object"
    assert report["total_entries"] == 300, \
        f"total_entries should be 300, got {report['total_entries']}"


# ── Intermediate tests — detection counts ─────────────────────────────────────

def test_privilege_escalation_count():
    """Exactly 12 privilege-escalation events must be detected."""
    gt_priv, _, _, _ = expected_counts()
    findings, report = load_outputs()
    count = sum(1 for f in findings if f["finding_type"] == "PRIVILEGE_ESCALATION")
    assert count == gt_priv, \
        f"Expected {gt_priv} PRIVILEGE_ESCALATION findings, got {count}"
    assert report.get("privilege_escalations") == gt_priv, \
        f"analysis_report.privilege_escalations should be {gt_priv}, got {report.get('privilege_escalations')}"


def test_privilege_escalation_entry_ids():
    """All privilege-escalation entry IDs must be correctly identified."""
    findings, _ = load_outputs()
    found_ids = {f["entry_id"] for f in findings if f["finding_type"] == "PRIVILEGE_ESCALATION"}
    missing = expected_privesc_entry_ids() - found_ids
    assert not missing, f"Missing privilege-escalation findings for: {sorted(missing)}"


def test_sequence_gap_detection():
    """Exactly 1 sequence-gap event must be detected."""
    _, gt_gaps, _, _ = expected_counts()
    findings, report = load_outputs()
    gap_findings = [f for f in findings if f["finding_type"] == "SEQUENCE_GAP"]
    assert len(gap_findings) == gt_gaps, \
        f"Expected {gt_gaps} SEQUENCE_GAP finding(s), got {len(gap_findings)}"
    assert gap_findings[0]["entry_id"] == expected_gap_entry_id(), \
        f"Expected gap at {expected_gap_entry_id()}, got {gap_findings[0]['entry_id']}"
    assert report.get("sequence_gaps") == gt_gaps, \
        f"analysis_report.sequence_gaps should be {gt_gaps}, got {report.get('sequence_gaps')}"


def test_timestamp_rollback_detection():
    """Exactly 5 timestamp rollbacks must be detected (all in sess-C)."""
    _, _, gt_roll, _ = expected_counts()
    findings, report = load_outputs()
    rb_findings = [f for f in findings if f["finding_type"] == "TIMESTAMP_ROLLBACK"]
    assert len(rb_findings) == gt_roll, \
        f"Expected {gt_roll} TIMESTAMP_ROLLBACK findings, got {len(rb_findings)}"
    found_ids = {f["entry_id"] for f in rb_findings}
    missing = expected_rollback_entry_ids() - found_ids
    assert not missing, f"Missing rollback findings for: {sorted(missing)}"
    assert report.get("timestamp_rollbacks") == gt_roll, \
        f"analysis_report.timestamp_rollbacks should be {gt_roll}, got {report.get('timestamp_rollbacks')}"


def test_checksum_tampered_detection():
    """Exactly 12 checksum-tampered entries must be detected."""
    _, _, _, gt_cs = expected_counts()
    findings, report = load_outputs()
    cs_findings = [f for f in findings if f["finding_type"] == "CHECKSUM_TAMPERED"]
    assert len(cs_findings) == gt_cs, \
        f"Expected {gt_cs} CHECKSUM_TAMPERED findings, got {len(cs_findings)}"
    found_ids = {f["entry_id"] for f in cs_findings}
    missing = expected_tampered_entry_ids() - found_ids
    assert not missing, f"Missing tampered findings for: {sorted(missing)}"
    assert report.get("checksum_tampered") == gt_cs, \
        f"analysis_report.checksum_tampered should be {gt_cs}, got {report.get('checksum_tampered')}"


# ── Risk score correctness ────────────────────────────────────────────────────

def test_finding_risk_scores_match_config():
    """Every finding must carry the risk_score configured for its type in audit_config.json."""
    findings, _ = load_outputs()
    wrong = [
        f"{f['entry_id']} ({f.get('finding_type')}): expected {EXPECTED_RISK_SCORES.get(f.get('finding_type'))}, got {f.get('risk_score')}"
        for f in findings
        if EXPECTED_RISK_SCORES.get(f.get("finding_type")) is not None
        and f.get("risk_score") != EXPECTED_RISK_SCORES[f["finding_type"]]
    ]
    assert not wrong, (
        "Findings with wrong risk_score — each type must use its own configured weight "
        "from audit_config.json risk_weights:\n" + "\n".join(wrong[:10])
    )


def test_timestamp_rollback_risk_scores():
    """Each TIMESTAMP_ROLLBACK finding must carry its own configured risk weight, not another type's."""
    findings, _ = load_outputs()
    rb = [f for f in findings if f["finding_type"] == "TIMESTAMP_ROLLBACK"]
    wrong = [(f["entry_id"], f["risk_score"]) for f in rb if f["risk_score"] != EXPECTED_RISK_SCORES["TIMESTAMP_ROLLBACK"]]
    assert not wrong, (
        f"TIMESTAMP_ROLLBACK findings have wrong risk_score — expected "
        f"{EXPECTED_RISK_SCORES['TIMESTAMP_ROLLBACK']} (risk_weights.TIMESTAMP_ROLLBACK), got: {wrong[:5]}"
    )


# ── Mandatory tests — risk accumulation ──────────────────────────────────────

def test_session_risk_scores():
    """Each session must carry the correct accumulated risk score."""
    _, report = load_outputs()
    session_risks = report.get("session_risks", {})
    for sess, expected in expected_session_risks().items():
        actual = session_risks.get(sess, "MISSING")
        assert actual == expected, \
            f"session_risks['{sess}'] should be {expected}, got {actual}"


def test_host_risk_score():
    """host_risk_score must equal the sum of all session risk scores."""
    _, report = load_outputs()
    actual = report.get("host_risk_score", "MISSING")
    assert actual == expected_host_risk(), \
        f"host_risk_score should be {expected_host_risk()}, got {actual}"


def test_no_false_positives_in_clean_sessions():
    """Sessions A and D have no violations; they must produce zero findings."""
    findings, _ = load_outputs()
    clean_sessions = {"sess-A", "sess-D"}
    dirty = [f for f in findings if f["session_id"] in clean_sessions]
    assert not dirty, \
        f"Found {len(dirty)} unexpected findings in clean sessions: " \
        f"{[f['entry_id'] for f in dirty[:5]]}"


def test_model_score():
    """Overall model_for_tests score must be >= 0.85."""
    s = score()
    assert s >= 0.85, f"model_for_tests score {s:.4f} < 0.85"
