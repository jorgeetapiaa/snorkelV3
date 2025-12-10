# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import csv
import json
from pathlib import Path


DATA_DIR = Path("/app/environment/data")
OUTPUT_DIR = Path("/app/output")


def _load_events():
    data = json.loads((DATA_DIR / "device_events.json").read_text())
    return data["events"], data["rotation_policy"]


def test_input_artifacts_exist():
    """Ensure required lab data is present for analysis."""
    for name in ["device_events.json", "slow_rotation_notes.md"]:
        path = DATA_DIR / name
        assert path.exists(), f"Missing input artifact: {path}"
        assert path.read_text().strip(), f"Input artifact {path} is empty"


def test_report_has_findings():
    """Report should cite suspicious device codes, IPs, and slow rotation context."""
    events, rotation = _load_events()
    report_path = OUTPUT_DIR / "hijack_report.md"
    assert report_path.exists(), "hijack_report.md is missing"

    text = report_path.read_text()
    assert text.endswith("\n"), "hijack_report.md must end with a trailing newline"
    for heading in ["# Summary", "# Confirmed Hijack Indicators", "# Evidence", "# Recommended Actions"]:
        assert heading in text, f"Missing heading '{heading}'"

    for code in ["dvc_8133", "dvc_4470"]:
        assert code in text, f"Report must mention suspicious device code {code}"

    for ip in ["185.199.108.153", "66.249.73.10", "66.249.73.11"]:
        assert ip in text, f"Report should reference source IP {ip}"

    assert str(rotation.get("device_code_ttl_seconds")) in text or "1200" in text, "TTL (1200) should be referenced"
    assert "slow" in text.lower() and "rotation" in text.lower(), "Report should mention slow rotation context"
    assert "N4KX-90PJ" in text, "Report should reference user_code data from events"
    assert "replay" in text.lower(), "Report should explicitly call out replay risk"


def test_suspicious_codes_csv():
    """CSV should enumerate replayed device codes with IP evidence and flags."""
    csv_path = OUTPUT_DIR / "suspicious_codes.csv"
    assert csv_path.exists(), "suspicious_codes.csv is missing"
    assert csv_path.read_text().endswith("\n"), "suspicious_codes.csv must end with a trailing newline"

    events, _rotation = _load_events()
    # Compute expected derived values from the data to discourage hardcoding
    expected = {}
    for code in {"dvc_8133", "dvc_4470"}:
        code_events = [ev for ev in events if ev["device_code"] == code]
        assert code_events, f"Expected events for {code} in the data"
        timestamps = sorted(ev["ts"] for ev in code_events)
        token_ips = sorted({ev["ip"] for ev in code_events if ev["event_type"] == "token_request" and ev.get("ip")})
        expected[code] = {
            "first_seen": timestamps[0],
            "last_seen": timestamps[-1],
            "source_ips": token_ips,
        }

    with csv_path.open() as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    expected_fields = [
        "device_code",
        "user_code",
        "user_id",
        "first_seen",
        "last_seen",
        "source_ips",
        "flags",
    ]
    assert reader.fieldnames == expected_fields, "CSV header is incorrect"
    assert rows, "suspicious_codes.csv should contain data rows"

    by_code = {row["device_code"]: row for row in rows}
    for required_code in ["dvc_8133", "dvc_4470"]:
        assert required_code in by_code, f"Expected row for {required_code}"

    # Validate IP coverage and derived timestamps from the actual data
    assert "185.199.108.153" in by_code["dvc_8133"]["source_ips"], "dvc_8133 row must include attacker IP"
    assert "66.249.73.10" in by_code["dvc_4470"]["source_ips"], "dvc_4470 row must include polling IP"
    assert expected["dvc_8133"]["first_seen"] == by_code["dvc_8133"]["first_seen"], "dvc_8133 first_seen should match earliest event timestamp"
    assert expected["dvc_8133"]["last_seen"] == by_code["dvc_8133"]["last_seen"], "dvc_8133 last_seen should match latest event timestamp"
    assert all(ip in by_code["dvc_8133"]["source_ips"] for ip in expected["dvc_8133"]["source_ips"]), "dvc_8133 source_ips should list all token_request IPs"
    assert expected["dvc_4470"]["first_seen"] == by_code["dvc_4470"]["first_seen"], "dvc_4470 first_seen should match earliest event timestamp"
    assert expected["dvc_4470"]["last_seen"] == by_code["dvc_4470"]["last_seen"], "dvc_4470 last_seen should match latest event timestamp"
    assert all(ip in by_code["dvc_4470"]["source_ips"] for ip in expected["dvc_4470"]["source_ips"]), "dvc_4470 source_ips should list all token_request IPs"

    assert "replay" in by_code["dvc_8133"]["flags"].lower(), "dvc_8133 flags should call out replay"
    assert any(term in by_code["dvc_8133"]["flags"].lower() for term in ["post-expiry", "post_expiry", "post-ttl"]), "dvc_8133 flags should cite post-expiry token grant"
    assert any(term in by_code["dvc_4470"]["flags"].lower() for term in ["pending", "no verification", "unverified"]), "dvc_4470 flags should note missing verification"


def test_detection_rule_json():
    """Detection rule should encode replay logic tied to slow rotation policy."""
    path = OUTPUT_DIR / "detection_rule.json"
    assert path.exists(), "detection_rule.json is missing"
    assert path.read_text().endswith("\n"), "detection_rule.json must end with a trailing newline"

    data = json.loads(path.read_text())
    for key in ["rule_id", "description", "rotation_assumptions", "detections", "queries"]:
        assert key in data, f"Missing key '{key}' in detection_rule.json"

    rotation = data["rotation_assumptions"]
    assert rotation.get("device_code_ttl_seconds") == 1200, "Rotation TTL must reflect input data (1200)"
    assert rotation.get("polling_interval_seconds") in {5, "5"}, "Polling interval should be captured from input data"

    detections = data["detections"]
    assert detections, "Detections list must not be empty"
    codes = {entry.get("device_code") for entry in detections}
    assert {"dvc_8133", "dvc_4470"}.issubset(codes), "Detections must cover both suspicious device codes"

    for entry in detections:
        assert entry.get("anomalies"), "Each detection must include anomalies"
        assert entry.get("evidence"), "Each detection must include evidence"
        if entry.get("device_code") == "dvc_8133":
            assert any("185.199.108.153" in ev for ev in entry["evidence"]), "dvc_8133 evidence must include attacker IP"
            assert any("post" in a.lower() or "multi" in a.lower() for a in entry["anomalies"]), "dvc_8133 anomalies should cite replay/multi-IP or post-expiry behavior"
        if entry.get("device_code") == "dvc_4470":
            assert any("66.249" in ev for ev in entry["evidence"]), "dvc_4470 evidence must include polling IPs"
            assert any("pending" in a.lower() or "verification" in a.lower() for a in entry["anomalies"]), "dvc_4470 anomalies should cite pending/no-verification behavior"

    assert data["queries"], "Queries list must not be empty"
    assert any(
        "device_code" in q and ("post" in q.lower() or "multi" in q.lower())
        for q in data["queries"]
    ), "Queries should reference replay or post-expiry logic"
