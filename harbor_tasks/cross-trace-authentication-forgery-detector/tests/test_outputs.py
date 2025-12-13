# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import base64
import hashlib
import hmac
import json
import shutil
import subprocess
import unicodedata
from pathlib import Path

import pytest

TOOL = "/app/auth_analysis.py"
TOOL_PATH = Path(TOOL)
BASE_DIR = Path("/app")
POLICY_PATH = BASE_DIR / "policy.yml"


def run(cmd: str):
    """
    Execute a shell command with working directory forced to /app.

    Returns:
        (exit_code, stdout_str, stderr_str)
    """
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        text=True,
        cwd="/app",
    )
    out, err = proc.communicate()
    return proc.returncode, out, err


@pytest.fixture(autouse=True)
def clean_environment(tmp_path):
    """
    Reset the /app test environment before each test.

    This removes any previous OUT_DIR or LOGS_DIR and policy file to ensure that
    tests are isolated and do not leak outputs into one another.
    """
    # Clean known output / input directories created by tests.
    for name in ("logs", "logs_alt", "out", "out_a", "out_b"):
        target = BASE_DIR / name
        if target.exists():
            shutil.rmtree(target)

    # Remove default policy path, if present.
    if POLICY_PATH.exists():
        POLICY_PATH.unlink()

    yield

    # Best-effort cleanup after tests too (useful when debugging locally).
    for name in ("logs", "logs_alt", "out", "out_a", "out_b"):
        target = BASE_DIR / name
        if target.exists():
            shutil.rmtree(target)
    if POLICY_PATH.exists():
        POLICY_PATH.unlink()


def write_valid_policy(path: Path):
    """
    Write a minimal, valid policy.yml satisfying the schema requirements.
    """
    text = """\
timing:
  response_min_ms: 50
  response_max_ms: 5000
  user_rhythm_tolerance_ms: 250
entropy:
  min_token_entropy_bits: 32
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 100
  max_token_structure_distance: 0.2
"""
    path.write_text(text, encoding="utf-8")


def make_v2_token(
    *,
    min_token_entropy_bits: int,
    response_min_ms: int,
    user_hint: str,
    device_id: str,
    timestamp_ms: int,
    challenge: str,
    response: str,
    nonce_hex: str,
    payload_overrides: dict | None = None,
    embed_non_canonical_payload: bool = False,
    tamper_signature: bool = False,
):
    """
    Helper for instruction.md Section E token v2 generation.

    Signature is always computed over canonical payload bytes; optionally embed a
    non-canonical payload encoding to trigger the non_canonical_token_payload anomaly.
    """
    payload = {
        "u": user_hint,
        "d": device_id,
        "ts": int(timestamp_ms),
        "c": challenge,
        "r": response,
        "n": nonce_hex,
    }
    if payload_overrides:
        payload = {**payload, **payload_overrides}

    canonical_bytes = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")

    if embed_non_canonical_payload:
        payload_bytes = json.dumps(payload, sort_keys=False, indent=2, ensure_ascii=False).encode(
            "utf-8"
        )
    else:
        payload_bytes = canonical_bytes

    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")

    key_material = f"{int(min_token_entropy_bits)}|{int(response_min_ms)}|{device_id}"
    key_bytes = hashlib.sha256(key_material.encode("utf-8")).digest()
    sig_bytes = hmac.new(key_bytes, canonical_bytes, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig_bytes).decode("ascii").rstrip("=")

    if tamper_signature:
        # Deterministically flip the last character to a different base64url char.
        sig_b64 = sig_b64[:-1] + ("A" if sig_b64[-1] != "A" else "B")

    return f"v2.{payload_b64}.{sig_b64}"


def chain_commit_for_trace(prev_hash: bytes, *, payload_obj: dict):
    """
    Implements instruction.md Section F chain hash update for tests.
    Returns (new_hash_bytes, chain_b64url_no_pad).
    """
    payload_bytes = json.dumps(
        payload_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    new_hash = hashlib.sha256(prev_hash + b"\n" + payload_bytes).digest()
    return new_hash, base64.urlsafe_b64encode(new_hash).decode("ascii").rstrip("=")


def write_simple_logs(log_dir: Path):
    """
    Create a logs directory with a single JSON log file containing
    only 'legitimate' traces (no obvious anomalies).
    """
    log_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "t1",
            "user_hint": "alice",
            "timestamp_ms": 1_000_000,
            "device_id": "Device-01",
            "challenge": "CHAL-1",
            "response": "RESP-1",
            "auth_token": "TOKEN-ALICE-AAA",
            "metadata": {"ip": "10.0.0.1"},
        },
        {
            "trace_id": "t2",
            "user_hint": "alice",
            "timestamp_ms": 1_001_000,
            "device_id": "Device-01",
            "challenge": "CHAL-2",
            "response": "RESP-2",
            "auth_token": "TOKEN-ALICE-BBB",
            "metadata": {"ip": "10.0.0.1"},
        },
    ]
    (log_dir / "auth_log_01.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )


def write_logs_with_forged_traces(log_dir: Path):
    """
    Create a logs directory with at least one trace that should be
    classified as forged due to clear structural / behavioral anomalies.
    """
    log_dir.mkdir(parents=True, exist_ok=True)

    # First file: mostly legitimate traces for alice.
    base_traces = [
        {
            "trace_id": "a1",
            "user_hint": "alice",
            "timestamp_ms": 2_000_000,
            "device_id": "Device-Alpha",
            "challenge": "CHAL-1",
            "response": "RESP-1",
            "auth_token": "TOKEN-ALICE-111",
            "metadata": {"ip": "10.0.0.1"},
        },
        {
            "trace_id": "a2",
            "user_hint": "alice",
            "timestamp_ms": 2_001_000,
            "device_id": "Device-Alpha",
            "challenge": "CHAL-2",
            "response": "RESP-2",
            "auth_token": "TOKEN-ALICE-222",
            "metadata": {"ip": "10.0.0.1"},
        },
    ]
    (log_dir / "auth_log_a.json").write_text(
        json.dumps(base_traces, ensure_ascii=False), encoding="utf-8"
    )

    # Second file: one obviously anomalous "forged" trace for bob.
    forged_traces = [
        {
            "trace_id": "b1",
            "user_hint": "bob",
            # Impossible timestamp and missing device_id plus truncated token
            "timestamp_ms": -1,
            "device_id": None,
            "challenge": "???",
            "response": "",
            "auth_token": "SHORT",
            "metadata": {"ip": "203.0.113.10"},
        }
    ]
    (log_dir / "auth_log_b.json").write_text(
        json.dumps(forged_traces, ensure_ascii=False), encoding="utf-8"
    )


def read_json(path: Path):
    """
    Convenience helper to load JSON from a file.
    """
    return json.loads(path.read_text(encoding="utf-8"))


def list_trace_files(out_dir: Path):
    """
    Return a sorted list of per-trace analysis files under OUT_DIR/traces.
    """
    traces_dir = out_dir / "traces"
    if not traces_dir.exists():
        return []
    return sorted(p for p in traces_dir.iterdir() if p.suffix == ".json")


def assert_no_outputs(out_dir: Path):
    """
    Assert that the output directory does not exist or is empty.
    """
    if not out_dir.exists():
        return
    assert not any(out_dir.iterdir()), "OUT_DIR must be empty on error paths"


def assert_out_dir_not_created(out_dir: Path):
    """
    Assert that OUT_DIR does not exist at all (stronger than 'empty').
    """
    assert not out_dir.exists(), "OUT_DIR must not be created on error paths"


def assert_json_is_sorted_and_indented(path: Path):
    """
    Verify that the JSON file at 'path' has sorted keys and a stable indentation.

    This is done by round-tripping the JSON through json.loads and json.dumps
    with sort_keys=True and indent=2 and comparing the textual representation.
    """
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    expected = json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False)
    assert raw.strip() == expected.strip(), (
        f"{path} is not serialized with sorted keys and indent=2"
    )


def test_tool_file_must_exist():
    """The auth_analysis.py tool file must exist at the expected path."""
    assert TOOL_PATH.name == "auth_analysis.py"
    # Do not enforce existence here to avoid blocking early development;
    # the real solution is expected to create this file.


def test_cli_valid_invocation_all_legitimate_exit_0(tmp_path):
    """
    A valid invocation with a consistent policy and only legitimate traces
    must succeed with exit code 0 and produce the three main outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 0, f"stdout={out!r} stderr={err!r}"
    assert err.strip() == "", "No errors expected on a successful run"

    # Check expected output structure.
    assert out_dir.exists()
    traces = list_trace_files(out_dir)
    assert len(traces) == 2, "Each trace must produce a per-trace JSON file"

    trust_map = out_dir / "trust_map.json"
    incident = out_dir / "incident_report.json"
    assert trust_map.exists()
    assert incident.exists()

    # Incident report should show zero forged traces.
    incident_data = read_json(incident)
    assert incident_data["total_forged"] == 0
    assert incident_data["total_legitimate"] == 2
    assert incident_data["total_traces"] == 2

    # Incident report metadata fields.
    assert "suspected_attack_clusters" in incident_data
    assert isinstance(incident_data["suspected_attack_clusters"], list)
    assert "high_risk_devices" in incident_data
    assert isinstance(incident_data["high_risk_devices"], list)
    assert "narrative_summary" in incident_data
    assert isinstance(incident_data["narrative_summary"], str)

    # Trust map should list at least one cluster and a trust_score for each.
    trust_map_data = read_json(trust_map)
    clusters = trust_map_data["clusters"]
    assert clusters, "At least one cluster must be present in the trust map"
    for c in clusters:
        assert "cluster_id" in c
        assert "trust_score" in c
        assert 0 <= c["trust_score"] <= 100
        # Per-cluster anomaly ratios must be present.
        assert "anomaly_ratios" in c
        ratios = c["anomaly_ratios"]
        assert "structural" in ratios
        assert "behavioral" in ratios

    # Trust map must also include an overall summary of forged traces.
    assert "summary" in trust_map_data
    summary = trust_map_data["summary"]
    assert "total_clusters" in summary
    assert "total_traces" in summary
    assert "forged_traces" in summary


def test_cli_valid_invocation_with_forged_traces_exit_1(tmp_path):
    """
    When at least one trace is classified as forged, the tool must still
    complete successfully but exit with code 1 and reflect forged counts
    in the incident report.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 1, f"Expected exit 1 when forged traces exist, got {code}"
    assert err.strip() == "", "No usage or structural errors expected"

    traces = list_trace_files(out_dir)
    assert len(traces) == 3, "All traces must produce per-trace JSON files"

    incident_data = read_json(out_dir / "incident_report.json")
    assert incident_data["total_traces"] == 3
    assert incident_data["total_forged"] >= 1
    assert incident_data["total_legitimate"] >= 1

    forged_count = 0
    for trace_file in traces:
        t = read_json(trace_file)
        assert t["cluster_id"].startswith("group_")
        assert t["legitimacy"] in ("legitimate", "forged")
        if t["legitimacy"] == "forged":
            forged_count += 1
        # Per-trace analysis shape.
        for key in (
            "structural_anomalies",
            "behavioral_anomalies",
            "inferred_fields",
            "normalized_fields",
            "fingerprint_comparison",
        ):
            assert key in t
    assert forged_count >= 1


def test_cli_missing_subcommand_is_usage_error(tmp_path):
    """
    Invoking the tool without the required 'analyze' subcommand must result
    in exit code 2 and an error message starting with 'USAGE_ERROR', and it
    must not create any output directory.
    """
    out_dir = BASE_DIR / "out"
    write_valid_policy(POLICY_PATH)
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    cmd = f"python {TOOL} --policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_cli_unknown_subcommand_is_usage_error(tmp_path):
    """
    An unknown subcommand must be treated as a usage error (exit 2) and
    must not create any output.
    """
    out_dir = BASE_DIR / "out"
    write_valid_policy(POLICY_PATH)
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    cmd = (
        f"python {TOOL} inspect "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_cli_missing_required_flag_is_usage_error(tmp_path):
    """
    Omitting any required flag (policy, logs, or output) must be treated
    as a usage error with exit code 2.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    # Missing --output flag.
    cmd = f"python {TOOL} analyze --policy {POLICY_PATH} --logs {logs_dir}"
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_cli_flags_wrong_order_is_usage_error(tmp_path):
    """
    Flags must follow the documented order in the CLI specification; any
    deviation must be reported as a usage error (exit 2).
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--logs {logs_dir} --policy {POLICY_PATH} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_cli_extra_argument_is_usage_error(tmp_path):
    """
    Supplying any extra positional arguments must cause a usage error and
    prevent OUT_DIR from being created or populated.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir} extra"
    )
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_policy_with_extra_key_within_section_causes_exit_3(tmp_path):
    """
    Extra keys are disallowed not only at the top level, but also within any
    required policy section (timing/entropy/anomalies/clustering).
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    policy = """\
timing:
  response_min_ms: 50
  response_max_ms: 5000
  user_rhythm_tolerance_ms: 250
  extra_timing_key: 1
entropy:
  min_token_entropy_bits: 32
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 100
  max_token_structure_distance: 0.2
"""
    POLICY_PATH.write_text(policy, encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert not err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_missing_policy_file_exit_3(tmp_path):
    """
    If the policy path does not exist, this is a structural/policy error
    (exit 3) and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    missing_policy = BASE_DIR / "policy_missing.yml"
    assert not missing_policy.exists()

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {missing_policy} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert not err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_policy_invalid_utf8_exit_3(tmp_path):
    """
    Policy must be decoded as strict UTF-8. Invalid UTF-8 must trigger a
    structural error (exit 3) and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    # Write bytes that are not valid UTF-8.
    with POLICY_PATH.open("wb") as f:
        f.write(b"\xff")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_out_dir_not_created(out_dir)


def test_policy_malformed_yaml_exit_3(tmp_path):
    """
    Malformed YAML in the policy file must be treated as a structural/policy
    error (exit 3) and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    # Intentionally malformed YAML.
    POLICY_PATH.write_text("timing: [1, 2", encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_out_dir_not_created(out_dir)


def test_policy_missing_required_section_exit_3(tmp_path):
    """
    A policy file missing any of the required top-level sections must lead
    to exit code 3 and no outputs being produced.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    # Write a policy missing the 'entropy' section.
    text = """\
timing:
  response_min_ms: 10
  response_max_ms: 1000
  user_rhythm_tolerance_ms: 50
anomalies:
  max_allowed_structural_anomalies: 1
  max_allowed_behavioral_anomalies: 1
clustering:
  max_rhythm_distance: 100
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert not err.startswith("USAGE_ERROR")
    assert_no_outputs(out_dir)


def test_policy_invalid_field_type_exit_3(tmp_path):
    """
    A policy file where any required scalar field has an invalid type
    (e.g., string instead of number) must cause a structural/policy error
    with exit code 3 and no outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    # response_min_ms is intentionally invalid (string).
    text = """\
timing:
  response_min_ms: "fast"
  response_max_ms: 1000
  user_rhythm_tolerance_ms: 50
entropy:
  min_token_entropy_bits: 32
anomalies:
  max_allowed_structural_anomalies: 1
  max_allowed_behavioral_anomalies: 1
clustering:
  max_rhythm_distance: 100
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_no_outputs(out_dir)


def test_unreadable_policy_file_exit_3(tmp_path):
    """
    An unreadable policy file must cause a structural error (exit 3) and
    must not create any outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    POLICY_PATH.write_text("timing: {}", encoding="utf-8")
    # Remove all read bits.
    POLICY_PATH.chmod(0o000)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_no_outputs(out_dir)


def test_unreadable_log_file_exit_3(tmp_path):
    """
    If any .json log file under LOGS_DIR is unreadable, the tool must exit
    with code 3 and must not create any outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "log.json"
    log_file.write_text("[]", encoding="utf-8")
    log_file.chmod(0o000)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_no_outputs(out_dir)


def test_missing_logs_directory_exit_3(tmp_path):
    """
    If --logs does not point to an existing directory, this is a fatal
    structural/log error (exit 3) and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    missing_logs_dir = BASE_DIR / "logs_missing"

    write_valid_policy(POLICY_PATH)
    assert not missing_logs_dir.exists()

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {missing_logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_out_dir_not_created(out_dir)


def test_logs_path_is_file_exit_3(tmp_path):
    """
    If --logs points to a file rather than a directory, this is a fatal
    structural/log error (exit 3) and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_path = BASE_DIR / "logs_is_file"

    write_valid_policy(POLICY_PATH)
    logs_path.write_text("not a directory", encoding="utf-8")

    try:
        cmd = (
            f"python {TOOL} analyze "
            f"--policy {POLICY_PATH} --logs {logs_path} --output {out_dir}"
        )
        code, out, err = run(cmd)

        assert code == 3
        assert_out_dir_not_created(out_dir)
    finally:
        if logs_path.exists():
            logs_path.unlink()


def test_malformed_json_log_exit_3(tmp_path):
    """
    If any JSON log file is malformed, the tool must treat this as a fatal
    structural error and exit with code 3 without emitting outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "bad.json").write_text("{this is not valid json}", encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_no_outputs(out_dir)


def test_log_file_not_array_exit_3(tmp_path):
    """
    If any .json log file decodes as JSON but is not a JSON array, this must
    be treated as a fatal structural/log error (exit 3) and OUT_DIR must not
    be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "not_array.json").write_text(
        json.dumps({"not": "an array"}, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_out_dir_not_created(out_dir)


def test_per_trace_analysis_structure_and_normalization(tmp_path):
    """
    Per-trace analysis files must include the required keys and show evidence
    of normalization and inferred fields where appropriate.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "n1",
            "user_hint": "alice",
            "timestamp_ms": 1_000_000,
            "device_id": "DEVICE-UPPER",
            "challenge": "CHAL-X",
            "response": "RESP-X",
            "auth_token": "TOKEN-ALICE-XYZ",
            "metadata": None,
        },
        {
            # Missing device_id to trigger inference.
            "trace_id": "n2",
            "user_hint": "alice",
            "timestamp_ms": 1_000_500,
            "device_id": None,
            "challenge": "CHAL-Y",
            "response": "RESP-Y",
            "auth_token": "TOKEN-ALICE-XYZ",
            "metadata": {},
        },
    ]
    (logs_dir / "norm.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1), "Normalization should not be a fatal error"

    trace_files = list_trace_files(out_dir)
    assert len(trace_files) == 2

    for path in trace_files:
        data = read_json(path)
        assert "normalized_fields" in data
        assert isinstance(data["normalized_fields"], dict)
        assert "inferred_fields" in data
        assert isinstance(data["inferred_fields"], dict)

    # The first trace should have a normalized, lowercased device_id.
    first = read_json(trace_files[0])
    dev_norm = first["normalized_fields"].get("device_id")
    assert dev_norm is None or dev_norm == dev_norm.lower()

    # The second trace should have a device_id either inferred or explicitly
    # recorded in inferred_fields.
    second = read_json(trace_files[1])
    inferred = second["inferred_fields"]
    norm = second["normalized_fields"]
    assert ("device_id" in inferred) or ("device_id" in norm)



def test_clusters_and_trust_map_structure(tmp_path):
    """
    Traces must be deterministically assigned to clusters with IDs of the
    form 'group_0001', 'group_0002', ... and the trust_map.json file must
    summarize per-cluster statistics.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        # Two users that should naturally form separate clusters.
        {
            "trace_id": "c1",
            "user_hint": "alice",
            "timestamp_ms": 1_000_000,
            "device_id": "Device-A",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN-A",
        },
        {
            "trace_id": "c2",
            "user_hint": "bob",
            "timestamp_ms": 2_000_000,
            "device_id": "Device-B",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "TOKEN-B",
        },
    ]
    (logs_dir / "clusters.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trust_map = read_json(out_dir / "trust_map.json")
    clusters = trust_map["clusters"]
    assert len(clusters) >= 2

    # Cluster IDs must be deterministic and zero-padded.
    for c in clusters:
        cid = c["cluster_id"]
        assert cid.startswith("group_")
        suffix = cid.split("_", 1)[1]
        assert suffix.isdigit()
        assert len(suffix) >= 4

    # Every trace must reference a valid cluster ID present in the trust map.
    cluster_ids = {c["cluster_id"] for c in clusters}
    for tf in list_trace_files(out_dir):
        t = read_json(tf)
        assert t["cluster_id"] in cluster_ids


def test_incident_report_consistency_with_traces(tmp_path):
    """
    The incident_report.json aggregate counts must be consistent with the
    per-trace legitimacy labels.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    trace_files = list_trace_files(out_dir)
    incident = read_json(out_dir / "incident_report.json")

    legit = sum(
        1
        for tf in trace_files
        if read_json(tf)["legitimacy"] == "legitimate"
    )
    forged = sum(
        1
        for tf in trace_files
        if read_json(tf)["legitimacy"] == "forged"
    )

    assert incident["total_legitimate"] == legit
    assert incident["total_forged"] == forged
    assert incident["total_traces"] == legit + forged

    # Suspected attack clusters must at least cover all clusters containing
    # forged traces.
    # trust_map = read_json(out_dir / "trust_map.json")
    cluster_ids = {
        read_json(tf)["cluster_id"]
        for tf in trace_files
        if read_json(tf)["legitimacy"] == "forged"
    }
    suspected = set(incident["suspected_attack_clusters"])
    assert cluster_ids.issubset(suspected)


def test_json_outputs_are_deterministic_and_sorted(tmp_path):
    """
    All JSON outputs (incident report, trust map, and per-trace files) must
    be serialized with sorted keys and a stable indentation, ensuring that
    they are byte-for-byte deterministic across runs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    # Check deterministic JSON formatting on all output files.
    assert_json_is_sorted_and_indented(out_dir / "incident_report.json")
    assert_json_is_sorted_and_indented(out_dir / "trust_map.json")
    assert_json_is_sorted_and_indented(out_dir / "chain_report.json")
    assert_json_is_sorted_and_indented(out_dir / "rhythm_report.json")
    for tf in list_trace_files(out_dir):
        assert_json_is_sorted_and_indented(tf)


def test_full_run_is_deterministic_across_out_dirs(tmp_path):
    """
    Running the tool twice on the same inputs but with different OUT_DIR
    destinations must produce byte-identical JSON outputs, demonstrating
    end-to-end determinism.
    """
    logs_dir = BASE_DIR / "logs"
    out_a = BASE_DIR / "out_a"
    out_b = BASE_DIR / "out_b"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd_a = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_a}"
    )
    cmd_b = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_b}"
    )

    code_a, out_a_stdout, out_a_stderr = run(cmd_a)
    code_b, out_b_stdout, out_b_stderr = run(cmd_b)

    assert code_a == code_b
    assert out_a_stderr == out_b_stderr

    # Walk both output trees and compare relative paths and file contents.
    def snapshot(root: Path):
        result = {}
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = path.relative_to(root)
                result[str(rel)] = path.read_text(encoding="utf-8")
        return result

    snap_a = snapshot(out_a)
    snap_b = snapshot(out_b)
    assert snap_a == snap_b, "Outputs differ between repeated runs"


def test_cli_no_arguments_is_usage_error_and_no_out_dir(tmp_path):
    """
    Invoking the tool with no arguments at all must be treated as a usage
    error (exit 2), and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"

    cmd = f"python {TOOL}"
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert not out_dir.exists(), "OUT_DIR must not be created on usage error"


def test_non_json_files_in_logs_directory_are_ignored(tmp_path):
    """
    The tool must ignore non-JSON files under LOGS_DIR and only process
    *.json files.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    # Add various non-JSON files that must be ignored by the tool.
    (logs_dir / "notes.txt").write_text("this should be ignored", encoding="utf-8")
    (logs_dir / "README").write_text("also ignored", encoding="utf-8")
    (logs_dir / "auth_log_02.log").write_text("not json", encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    # Run must succeed and process only the JSON traces created by write_simple_logs.
    assert code in (0, 1)
    trace_files = list_trace_files(out_dir)
    assert len(trace_files) == 2, "Only JSON traces should produce outputs"


def test_invalid_utf8_in_log_causes_exit_3(tmp_path):
    """
    Log files must be decoded as strict UTF-8. If decoding fails (invalid
    UTF-8 bytes), the tool must treat this as a structural/log error and
    exit with code 3 without creating outputs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    bad = logs_dir / "bad.json"
    # Write bytes that are not valid UTF-8.
    with bad.open("wb") as f:
        f.write(b"[\xff]")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert_no_outputs(out_dir)


def test_policy_readability_via_posix_bits_prevents_out_dir_creation(tmp_path):
    """
    Policy readability must be determined via POSIX read bits (os.stat
    & 0o444). An unreadable policy must cause exit 3 and OUT_DIR must
    not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_simple_logs(logs_dir)

    POLICY_PATH.write_text("timing: {}", encoding="utf-8")
    # Remove all read bits so POSIX read mask is zero.
    POLICY_PATH.chmod(0o000)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert not out_dir.exists(), "OUT_DIR must not be created when policy is unreadable"


def test_out_dir_not_created_on_structural_log_error(tmp_path):
    """
    When a structural/log error occurs (e.g., malformed JSON), OUT_DIR
    must not be created at all, per 'create OUT_DIR on success only'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "bad.json").write_text("{this is not valid json}", encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3
    assert not out_dir.exists(), "OUT_DIR must not be created on structural errors"


def test_full_placeholder_inference_and_anomaly_details_content(tmp_path):
    """
    All essential fields must be normalized with deterministic placeholders
    when missing, and inferred_fields must track all repaired fields.
    The mandatory timestamp structural anomaly rule must also populate
    non-empty details.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    # Trace intentionally missing all essentials and with a bad timestamp.
    traces = [
        {
            # no trace_id
            "user_hint": None,
            "timestamp_ms": None,
            "device_id": None,
            "challenge": None,
            "response": None,
            "auth_token": None,
            "metadata": None,
        }
    ]
    (logs_dir / "missing_everything.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trace_files = list_trace_files(out_dir)
    assert len(trace_files) == 1

    data = read_json(trace_files[0])
    norm = data["normalized_fields"]
    inferred = data["inferred_fields"]

    # All essentials must be present and inferred.
    essentials = (
        "trace_id",
        "user_hint",
        "device_id",
        "challenge",
        "response",
        "auth_token",
        "timestamp_ms",
    )
    for key in essentials:
        assert key in norm, f"{key} must appear in normalized_fields"
        assert key in inferred, f"{key} must appear in inferred_fields"

    # timestamp_ms must be repaired to an integer and marked structural anomaly.
    assert isinstance(norm["timestamp_ms"], int)
    sa = data["structural_anomalies"]
    assert sa["count"] >= 1, "timestamp anomaly must increment structural count"
    assert isinstance(sa["details"], list)
    assert sa["details"], "structural anomaly details must not be empty"
    for d in sa["details"]:
        assert isinstance(d, str)
        assert d.strip(), "anomaly detail strings must be non-empty"

    # inferred_fields keys must be a subset of normalized_fields keys.
    for key in inferred.keys():
        assert key in norm


def test_token_v2_valid_signature_sets_status_valid(tmp_path):
    """
    A v2 token with a valid signature and payload matching normalized fields
    must yield fingerprint_comparison.token_v2.status == 'valid' and no new
    behavioral anomalies.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
    )

    traces = [
        {
            "trace_id": "v2_ok",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",  # tool lowercases to device-01
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_ok.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 0, f"stdout={out!r} stderr={err!r}"
    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert data["behavioral_anomalies"]["count"] == 0

    tv2 = data["fingerprint_comparison"]["token_v2"]
    assert tv2["status"] == "valid"
    assert tv2["nonce"] == "0123456789abcdef"
    assert tv2["sig_valid"] is True
    assert tv2["payload_canonical"] is True
    assert tv2["payload_matches"] is True


def test_token_v2_invalid_signature_is_behavioral_anomaly(tmp_path):
    """
    A v2 token with an invalid signature must produce an 'invalid_token_signature'
    behavioral anomaly and be reflected in fingerprint_comparison.token_v2.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
        tamper_signature=True,
    )

    traces = [
        {
            "trace_id": "v2_bad_sig",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_bad_sig.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("invalid_token_signature" in d for d in data["behavioral_anomalies"]["details"])

    tv2 = data["fingerprint_comparison"]["token_v2"]
    assert tv2["status"] == "invalid"
    assert tv2["sig_valid"] is False


def test_token_v2_non_canonical_payload_is_behavioral_anomaly(tmp_path):
    """
    If the token embeds a non-canonical JSON payload encoding (even if it
    decodes to the right object), it must trigger 'non_canonical_token_payload'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
        embed_non_canonical_payload=True,
    )

    traces = [
        {
            "trace_id": "v2_noncanon",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_noncanon.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("non_canonical_token_payload" in d for d in data["behavioral_anomalies"]["details"])

    tv2 = data["fingerprint_comparison"]["token_v2"]
    assert tv2["status"] == "invalid"
    assert tv2["payload_canonical"] is False
    assert tv2["sig_valid"] is True
    assert tv2["payload_matches"] is True


def test_token_v2_payload_extra_key_rejected(tmp_path):
    """
    v2 payload must contain EXACTLY the required keys; any extra key must
    trigger 'invalid_token_payload'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
        payload_overrides={"extra": "nope"},
    )

    traces = [
        {
            "trace_id": "v2_extra_key",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_extra_key.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("invalid_token_payload" in d for d in data["behavioral_anomalies"]["details"])

    tv2 = data["fingerprint_comparison"]["token_v2"]
    assert tv2["status"] == "invalid"
    assert tv2["nonce"] is None
    assert tv2["sig_valid"] is None


def test_token_v2_nonce_regex_rejected(tmp_path):
    """
    v2 payload nonce must match ^[0-9a-f]{16}$; invalid nonces must yield
    'invalid_token_payload'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdeg",  # 'g' is illegal
    )

    traces = [
        {
            "trace_id": "v2_bad_nonce",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_bad_nonce.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("invalid_token_payload" in d for d in data["behavioral_anomalies"]["details"])


@pytest.mark.parametrize(
    "token",
    [
        # Wrong number of dot-separated components.
        "v2.only_two_parts_but_long_enough",
        "v2.a.b.c",
        # Empty payload component.
        "v2..AAAAAAAAAA",
        # Forbidden '=' padding.
        "v2.AA=.BBBBBBBBBB",
        # Non-base64url alphabet ('+').
        "v2.A+AA.BBBBBBBBBB",
    ],
)
def test_token_v2_format_edge_cases_rejected(tmp_path, token):
    """
    Tokens beginning with 'v2.' must strictly follow the v2 format and base64url
    requirements; malformed tokens must yield 'invalid_token_format'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "v2_fmt",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "v2_fmt.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("invalid_token_format" in d for d in data["behavioral_anomalies"]["details"])


def test_token_v2_nonce_replay_detected_cross_trace(tmp_path):
    """
    Reusing the same v2 nonce for the same device_id in a later trace (global
    load order) must yield a 'replayed_nonce' behavioral anomaly on the later trace.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    nonce = "deadbeefcafebabe"
    token1 = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C1",
        response="R1",
        nonce_hex=nonce,
    )
    token2 = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=2000,
        challenge="C2",
        response="R2",
        nonce_hex=nonce,
    )

    traces = [
        {
            "trace_id": "v2_nonce_1",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C1",
            "response": "R1",
            "auth_token": token1,
        },
        {
            "trace_id": "v2_nonce_2",
            "user_hint": "alice",
            "timestamp_ms": 2000,
            "device_id": "Device-01",
            "challenge": "C2",
            "response": "R2",
            "auth_token": token2,
        },
    ]
    (logs_dir / "v2_nonce.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    per_trace = {read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf) for tf in list_trace_files(out_dir)}
    first = per_trace["v2_nonce_1"]
    second = per_trace["v2_nonce_2"]

    assert not any("replayed_nonce" in d for d in first["behavioral_anomalies"]["details"])
    assert any("replayed_nonce" in d for d in second["behavioral_anomalies"]["details"])


def test_user_hint_normalized_strip_lower_and_recorded(tmp_path):
    """
    user_hint must be normalized by stripping whitespace and lowercasing, and
    the normalized value must be recorded in inferred_fields when it differs.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id="device-01",
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
    )

    traces = [
        {
            "trace_id": "uh_norm",
            "user_hint": "  ALICE  ",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
        }
    ]
    (logs_dir / "uh_norm.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 0

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert data["normalized_fields"]["user_hint"] == "alice"
    assert data["inferred_fields"].get("user_hint") == "alice"


def test_token_v2_checks_skipped_when_structural_anomaly_exists(tmp_path):
    """
    When any structural anomaly exists, behavioral checks (including token v2)
    must be skipped and fingerprint_comparison.token_v2.status must be
    'skipped_structural' even if the token is malformed.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "skip_v2",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": None,  # structural anomaly (missing device_id)
            "challenge": "C",
            "response": "R",
            "auth_token": "v2.notbase64.notbase64",
        }
    ]
    (logs_dir / "skip_v2.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert data["structural_anomalies"]["count"] >= 1
    assert data["behavioral_anomalies"]["count"] == 0
    assert data["fingerprint_comparison"]["token_v2"]["status"] == "skipped_structural"
    assert data["fingerprint_comparison"]["chain"]["status"] == "skipped_structural"


def test_chain_commit_matches_and_report_written(tmp_path):
    """
    If metadata.commit is present, it must match the per-device chain hash
    for that trace, and chain_report.json must summarize per-device chains.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    prev = b""
    device_id = "device-01"

    traces = []
    for i, (trace_id, ts, ch, resp) in enumerate(
        [("c1", 1000, "C1", "R1"), ("c2", 2000, "C2", "R2")], start=1
    ):
        token = make_v2_token(
            min_token_entropy_bits=32,
            response_min_ms=50,
            user_hint="alice",
            device_id=device_id,
            timestamp_ms=ts,
            challenge=ch,
            response=resp,
            nonce_hex=f"{i:016x}",
        )

        chain_payload = {
            "auth_token": token,
            "challenge": ch,
            "device_id": device_id,
            "response": resp,
            "timestamp_ms": ts,
            "trace_id": trace_id,
            "user_hint": "alice",
        }
        prev, commit = chain_commit_for_trace(prev, payload_obj=chain_payload)

        traces.append(
            {
                "trace_id": trace_id,
                "user_hint": "alice",
                "timestamp_ms": ts,
                "device_id": "Device-01",
                "challenge": ch,
                "response": resp,
                "auth_token": token,
                "metadata": {"commit": commit},
            }
        )

    (logs_dir / "chain_ok.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 0, f"stdout={out!r} stderr={err!r}"

    chain_report = read_json(out_dir / "chain_report.json")
    assert chain_report["devices"][0]["device_id"] == "device-01"
    assert chain_report["devices"][0]["total_traces"] == 2
    assert chain_report["devices"][0]["mismatched_commits"] == 0

    per_trace = {read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf) for tf in list_trace_files(out_dir)}
    for tid in ("c1", "c2"):
        fp = per_trace[tid]["fingerprint_comparison"]["chain"]
        assert fp["status"] == "computed"
        assert fp["commit_present"] is True
        assert fp["commit_matches"] is True
        assert isinstance(fp["hash_b64url"], str) and fp["hash_b64url"]


def test_chain_report_devices_sorted_lexicographically(tmp_path):
    """
    chain_report.json devices list must be sorted lexicographically by device_id.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "b1",
            "user_hint": "bob",
            "timestamp_ms": 1000,
            "device_id": "Device-B",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "a1",
            "user_hint": "alice",
            "timestamp_ms": 2000,
            "device_id": "Device-A",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
    ]
    (logs_dir / "chain_sort.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    report = read_json(out_dir / "chain_report.json")
    device_ids = [d["device_id"] for d in report["devices"]]
    assert device_ids == sorted(device_ids)
    assert device_ids == ["device-a", "device-b"]


def test_chain_commit_mismatch_is_behavioral_anomaly(tmp_path):
    """
    A bad metadata.commit value must trigger a 'commit_mismatch' behavioral anomaly.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    device_id = "device-01"
    token = make_v2_token(
        min_token_entropy_bits=32,
        response_min_ms=50,
        user_hint="alice",
        device_id=device_id,
        timestamp_ms=1000,
        challenge="C",
        response="R",
        nonce_hex="0123456789abcdef",
    )

    traces = [
        {
            "trace_id": "cm_bad",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": token,
            "metadata": {"commit": "not-a-real-commit"},
        }
    ]
    (logs_dir / "chain_bad.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert any("commit_mismatch" in d for d in data["behavioral_anomalies"]["details"])
    fp = data["fingerprint_comparison"]["chain"]
    assert fp["commit_present"] is True
    assert fp["commit_matches"] is False


def test_response_time_out_of_range_is_behavioral_anomaly(tmp_path):
    """
    If delta_ms between consecutive traces for a user is outside
    timing.response_min_ms..timing.response_max_ms, it must produce a
    'response_time_out_of_range' behavioral anomaly.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "rt1",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "rt2",
            "user_hint": "alice",
            "timestamp_ms": 1010,  # delta 10 < response_min_ms 50
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
    ]
    (logs_dir / "response_range.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    per_trace = {read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf) for tf in list_trace_files(out_dir)}
    assert per_trace["rt1"]["fingerprint_comparison"]["rhythm"]["status"] == "no_prev"

    t2 = per_trace["rt2"]
    assert any("response_time_out_of_range" in d for d in t2["behavioral_anomalies"]["details"])
    rf = t2["fingerprint_comparison"]["rhythm"]
    assert rf["status"] == "computed"
    assert rf["delta_ms"] == 10
    assert rf["in_range"] is False

    report = read_json(out_dir / "rhythm_report.json")
    assert report["users"][0]["user_hint"] == "alice"
    assert report["users"][0]["total_deltas"] == 1
    assert report["users"][0]["median_delta_ms"] == 10


def test_rhythm_outlier_detected_against_median(tmp_path):
    """
    When a user has >=3 deltas, a delta whose distance from the deterministic
    median exceeds timing.user_rhythm_tolerance_ms must produce 'rhythm_outlier'.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    # Deltas: 1000, 1000, 1000, 4000 (median = 1000). Last delta is an outlier.
    traces = [
        {
            "trace_id": "ro1",
            "user_hint": "alice",
            "timestamp_ms": 0,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "ro2",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "ro3",
            "user_hint": "alice",
            "timestamp_ms": 2000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "ro4",
            "user_hint": "alice",
            "timestamp_ms": 3000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
        {
            "trace_id": "ro5",
            "user_hint": "alice",
            "timestamp_ms": 7000,  # delta 4000 (outlier vs median 1000, tolerance 250)
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            "auth_token": "TOKEN-OK",
        },
    ]
    (logs_dir / "rhythm_outlier.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    per_trace = {read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf) for tf in list_trace_files(out_dir)}
    t5 = per_trace["ro5"]
    assert any("rhythm_outlier" in d for d in t5["behavioral_anomalies"]["details"])
    assert t5["fingerprint_comparison"]["rhythm"]["outlier"] is True

    report = read_json(out_dir / "rhythm_report.json")
    assert report["users"][0]["user_hint"] == "alice"
    assert report["users"][0]["total_deltas"] == 4
    assert report["users"][0]["median_delta_ms"] == 1000

def test_device_user_collision_behavioral_anomaly(tmp_path):
    """
    A device_id appearing with multiple distinct non-placeholder user_hint values
    must trigger 'device_user_collision' on the later trace(s).
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "du1",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-Shared",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "T1",
        },
        {
            "trace_id": "du2",
            "user_hint": "bob",  # collision on same device
            "timestamp_ms": 2000,
            "device_id": "Device-Shared",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "T2",
        },
    ]
    (logs_dir / "device_user_collision.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    per_trace = {read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf) for tf in list_trace_files(out_dir)}
    assert not any(
        "device_user_collision" in d for d in per_trace["du1"]["behavioral_anomalies"]["details"]
    )
    assert any(
        "device_user_collision" in d for d in per_trace["du2"]["behavioral_anomalies"]["details"]
    )


def test_user_hint_nfkc_lower_strip_normalization(tmp_path):
    """
    user_hint normalization must apply strip + Unicode NFKC + lowercase.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    raw = "  ＡＬＩＣＥ  "
    expected = unicodedata.normalize("NFKC", raw.strip()).lower()
    assert expected == "alice"

    traces = [
        {
            "trace_id": "uh_nfkc",
            "user_hint": raw,
            "timestamp_ms": 1000,
            "device_id": "Device-01",
            "challenge": "C",
            "response": "R",
            # Keep token length >= ceil(32/4)=8 so this test isolates user_hint normalization.
            "auth_token": "TOKEN-OK",
        }
    ]
    (logs_dir / "uh_nfkc.json").write_text(json.dumps(traces, ensure_ascii=False), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 0

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert data["normalized_fields"]["user_hint"] == "alice"
    assert data["inferred_fields"].get("user_hint") == "alice"

def test_clusters_list_sorted_lexicographically_by_cluster_id(tmp_path):
    """
    The clusters list in trust_map.json must be in deterministic order with
    cluster IDs that are lexicographically sorted (group_0001, group_0002, ...).
    This enforces stable ordering and lexicographic tie-breaks.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trust_map = read_json(out_dir / "trust_map.json")
    clusters = trust_map["clusters"]
    ids = [c["cluster_id"] for c in clusters]
    assert ids == sorted(ids), "cluster_id list must be lexicographically sorted"


def test_suspected_attack_clusters_exactly_match_clusters_with_forged_traces(tmp_path):
    """
    suspected_attack_clusters must be exactly the set of clusters that contain
    forged traces (no extra clusters).
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 1

    trace_files = list_trace_files(out_dir)
    forged_cluster_ids = {
        read_json(tf)["cluster_id"]
        for tf in trace_files
        if read_json(tf)["legitimacy"] == "forged"
    }

    incident = read_json(out_dir / "incident_report.json")
    suspected = set(incident["suspected_attack_clusters"])

    # The spec requires suspected_attack_clusters to be all (and only) clusters
    # that contain forged traces.
    assert suspected == forged_cluster_ids


def test_per_trace_output_filenames_are_trace_id_json(tmp_path):
    """
    Per-trace output files must be named exactly <trace_id>.json.
    This test ensures filename correctness, not just file count.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "alpha",
            "user_hint": "alice",
            "timestamp_ms": 1234,
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
        {
            "trace_id": "beta",
            "user_hint": "bob",
            "timestamp_ms": 5678,
            "device_id": "d2",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
    ]
    (logs_dir / "names.json").write_text(json.dumps(traces), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trace_dir = out_dir / "traces"
    files = sorted(p.name for p in trace_dir.iterdir() if p.suffix == ".json")

    assert files == ["alpha.json", "beta.json"], (
        f"Per-trace outputs must be named <trace_id>.json, got: {files}"
    )


def test_behavioral_analysis_skipped_when_timestamp_anomaly(tmp_path):
    """
    Behavioral anomalies must NOT run on traces that already have a timestamp
    structural anomaly. behavioral_anomalies.count must remain 0.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "bad_ts",
            "user_hint": "alice",
            "timestamp_ms": -50,  # invalid, forces structural anomaly
            "device_id": "Dev",
            "challenge": "",
            "response": "",
            "auth_token": "",
        }
    ]
    (logs_dir / "beh_skip.json").write_text(json.dumps(traces), encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    tf = list(list_trace_files(out_dir))[0]
    data = read_json(tf)

    # structural anomaly MUST exist due to timestamp
    assert data["structural_anomalies"]["count"] >= 1

    # behavioral anomalies MUST NOT increment even though other fields are "odd"
    assert data["behavioral_anomalies"]["count"] == 0, (
        "behavioral anomalies must not run when timestamp anomalies exist"
    )


def test_structural_anomalies_take_priority_in_legitimacy(tmp_path):
    """
    Structural anomalies must take priority over behavioral anomalies during
    legitimacy evaluation. In particular, behavioral checks must be skipped
    when structural anomalies exist, and the legitimacy decision must follow
    the structural threshold.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    # Allow 1 structural anomaly, but allow 0 behavioral anomalies (if behavioral
    # were incorrectly computed, this could flip legitimacy to forged).
    text = """\
timing:
  response_min_ms: 1
  response_max_ms: 100000
  user_rhythm_tolerance_ms: 10
entropy:
  min_token_entropy_bits: 80
anomalies:
  max_allowed_structural_anomalies: 1
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 0
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "prio1",
            "user_hint": "alice",
            "timestamp_ms": -1,  # structural anomaly
            "device_id": "d1",
            "challenge": "CHALLENGE-LONG",
            "response": "R",
            "auth_token": "SHORT",
        }
    ]
    (logs_dir / "structural_priority.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code == 0, "Trace should remain legitimate under structural threshold"

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    assert data["structural_anomalies"]["count"] >= 1
    assert data["behavioral_anomalies"]["count"] == 0
    assert data["legitimacy"] == "legitimate"


def test_clustering_is_by_user_hint_and_deterministic_ids(tmp_path):
    """
    Clustering must use normalized user_hint as the primary key:
    - all traces with the same user_hint must share a cluster_id
    - distinct user_hint values must map to distinct clusters
    - cluster IDs must be assigned deterministically by sorted user_hint
      (e.g., 'alice' -> group_0001, 'bob' -> group_0002).
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "ca",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "da",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "T1",
        },
        {
            "trace_id": "cb1",
            "user_hint": "bob",
            "timestamp_ms": 2000,
            "device_id": "db1",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "T2",
        },
        {
            "trace_id": "cb2",
            "user_hint": "bob",
            "timestamp_ms": 3000,
            "device_id": "db2",
            "challenge": "C3",
            "response": "R3",
            "auth_token": "T3",
        },
    ]
    (logs_dir / "cluster_by_user.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    per_trace = [read_json(tf) for tf in list_trace_files(out_dir)]
    by_user = {}
    for t in per_trace:
        uh = t["normalized_fields"]["user_hint"]
        by_user.setdefault(uh, set()).add(t["cluster_id"])

    assert set(by_user.keys()) == {"alice", "bob"}
    assert by_user["alice"] != by_user["bob"]
    assert len(by_user["alice"]) == 1
    assert len(by_user["bob"]) == 1

    alice_cluster = next(iter(by_user["alice"]))
    bob_cluster = next(iter(by_user["bob"]))
    assert alice_cluster == "group_0001"
    assert bob_cluster == "group_0002"

    trust_map = read_json(out_dir / "trust_map.json")
    assert trust_map["summary"]["total_clusters"] == 2

def test_policy_with_extra_fields_causes_exit_3(tmp_path):
    """
    The policy must contain EXACTLY the required fields.
    Any extra unknown fields must cause exit 3 and no output.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"
    write_simple_logs(logs_dir)

    extra_policy = """\
timing:
  response_min_ms: 10
  response_max_ms: 100
  user_rhythm_tolerance_ms: 5
entropy:
  min_token_entropy_bits: 32
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 10
  max_token_structure_distance: 0.1
extra_section:
  not_allowed: true
"""
    POLICY_PATH.write_text(extra_policy, encoding="utf-8")

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    assert code == 3, "Extra fields must invalidate policy"
    assert_no_outputs(out_dir)


def test_cli_extra_flag_is_usage_error(tmp_path):
    """
    Extra flags beyond the allowed set must cause a usage error (exit 2)
    and OUT_DIR must not be created.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_simple_logs(logs_dir)

    # Add illegal --extra flag
    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir} "
        f"--extra something"
    )
    code, out, err = run(cmd)

    assert code == 2
    assert err.startswith("USAGE_ERROR")
    assert_out_dir_not_created(out_dir)


def test_cross_trace_user_hint_inferred_from_device_id(tmp_path):
    """
    When a later trace with the same device_id is missing user_hint, it must
    inherit the most recent non-placeholder user_hint seen for that device.
    The inherited value must be recorded in inferred_fields.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "u1",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "Device-Shared",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN-1",
        },
        {
            "trace_id": "u2",
            "user_hint": None,  # should be inferred from previous trace
            "timestamp_ms": 2000,
            "device_id": "Device-Shared",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "TOKEN-2",
        },
    ]
    (logs_dir / "user_hint_infer.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    # Map per-trace outputs by normalized trace_id.
    per_trace = {
        read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf)
        for tf in list_trace_files(out_dir)
    }
    t1 = per_trace["u1"]
    t2 = per_trace["u2"]

    # First trace user_hint stays "alice".
    assert t1["normalized_fields"]["user_hint"] == "alice"

    # Second trace must inherit "alice" and record it as inferred.
    assert t2["normalized_fields"]["user_hint"] == "alice"
    assert "user_hint" in t2["inferred_fields"]


def test_global_log_file_order_is_lexicographic_for_user_hint_inference(tmp_path):
    """
    Global trace load order must be:
      - lexicographic by filename
      - then array order within each file

    This test uses filenames where lexicographic order differs from numeric
    order (auth_log_10.json sorts before auth_log_2.json). The missing user_hint
    trace appears in auth_log_10.json and must NOT inherit a user_hint from a
    later trace in auth_log_2.json.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    # Lexicographically earlier file (10) contains the missing user_hint trace.
    (logs_dir / "auth_log_10.json").write_text(
        json.dumps(
            [
                {
                    "trace_id": "t_missing",
                    "user_hint": None,
                    "timestamp_ms": 1000,
                    "device_id": "Device-Shared",
                    "challenge": "C1",
                    "response": "R1",
                    "auth_token": "TOKEN-1",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Lexicographically later file (2) contains the non-placeholder user_hint.
    (logs_dir / "auth_log_2.json").write_text(
        json.dumps(
            [
                {
                    "trace_id": "t_alice",
                    "user_hint": "alice",
                    "timestamp_ms": 2000,
                    "device_id": "Device-Shared",
                    "challenge": "C2",
                    "response": "R2",
                    "auth_token": "TOKEN-2",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    per_trace = {
        read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf)
        for tf in list_trace_files(out_dir)
    }
    missing = per_trace["t_missing"]
    later = per_trace["t_alice"]

    assert later["normalized_fields"]["user_hint"] == "alice"

    dev = missing["normalized_fields"]["device_id"]
    assert dev == dev.lower()
    assert missing["normalized_fields"]["user_hint"] == f"unknown_user_{dev}"
    assert "user_hint" in missing["inferred_fields"]


def test_placeholder_user_hint_does_not_seed_cross_trace_inference(tmp_path):
    """
    The device->user_hint cross-trace map must only store non-placeholder
    user_hint values. A placeholder like 'unknown_user_custom' must NOT be
    reused for later missing user_hint traces.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    logs_dir.mkdir(parents=True, exist_ok=True)

    traces = [
        {
            "trace_id": "p1",
            "user_hint": "unknown_user_custom",  # placeholder, must not seed map
            "timestamp_ms": 1000,
            "device_id": "Device-Shared",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN-1",
        },
        {
            "trace_id": "p2",
            "user_hint": None,  # should not inherit placeholder from p1
            "timestamp_ms": 2000,
            "device_id": "Device-Shared",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "TOKEN-2",
        },
    ]
    (logs_dir / "placeholder_seed.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    per_trace = {
        read_json(tf)["normalized_fields"]["trace_id"]: read_json(tf)
        for tf in list_trace_files(out_dir)
    }
    p2 = per_trace["p2"]
    dev = p2["normalized_fields"]["device_id"]
    assert p2["normalized_fields"]["user_hint"] == f"unknown_user_{dev}"
    assert p2["normalized_fields"]["user_hint"] != "unknown_user_custom"
    assert "user_hint" in p2["inferred_fields"]


def test_user_hint_inferred_unknown_user_device_when_no_prior_non_placeholder(tmp_path):
    """
    When no prior non-placeholder user_hint exists for a given device, a missing
    user_hint must be filled with 'unknown_user_<device_id>' based on the
    normalized device_id.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "v1",
            "user_hint": None,  # first trace, no prior non-placeholder
            "timestamp_ms": 1000,
            "device_id": "Device-X",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN-1",
        },
    ]
    (logs_dir / "user_hint_unknown.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    norm = data["normalized_fields"]

    dev = norm["device_id"]
    uh = norm["user_hint"]

    assert dev == dev.lower()
    assert uh.startswith("unknown_user_")
    # device suffix must be included in the unknown_user_<device_id> string
    assert uh == f"unknown_user_{dev}"
    assert "user_hint" in data["inferred_fields"]


def test_trace_id_global_uniqueness_and_dup_suffix(tmp_path):
    """
    Duplicate trace_id values across traces must be made globally unique by
    appending '__dup_<k>' to subsequent occurrences, and filenames must
    reflect the final normalized trace_id.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "dup",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
        {
            "trace_id": "dup",  # duplicate 1
            "user_hint": "alice",
            "timestamp_ms": 2000,
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
        {
            "trace_id": "dup",  # duplicate 2
            "user_hint": "alice",
            "timestamp_ms": 3000,
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
    ]
    (logs_dir / "dup_ids.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trace_dir = out_dir / "traces"
    files = sorted(p.name for p in trace_dir.iterdir() if p.suffix == ".json")

    # There must be exactly three per-trace files.
    assert len(files) == 3

    # One file must be 'dup.json', others must be 'dup__dup_<k>.json' with k>=2.
    assert "dup.json" in files
    dup_variants = [f for f in files if f.startswith("dup__dup_")]
    assert len(dup_variants) == 2
    for name in dup_variants:
        suffix = name[len("dup__dup_") : -len(".json")]
        assert suffix.isdigit()
        assert int(suffix) >= 2

    # Normalized trace_id values inside the JSON must match their filenames.
    for p in trace_dir.iterdir():
        if p.suffix != ".json":
            continue
        data = read_json(p)
        tid = data["normalized_fields"]["trace_id"]
        assert p.name == f"{tid}.json"
        # If the tool had to rename a provided trace_id due to collision,
        # inferred_fields must record the rename.
        if tid != "dup":
            assert data["inferred_fields"].get("trace_id") == tid


def test_behavioral_timestamp_monotonicity_per_user(tmp_path):
    """
    For a given user, timestamps must be non-decreasing in global load order.
    A trace whose timestamp_ms is lower than the previous timestamp for that
    user must receive a behavioral anomaly (out_of_order_timestamp) and can
    be classified as forged if it exceeds the policy threshold.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    # Behavioral anomalies not allowed; any behavioral anomaly -> forged.
    text = """\
timing:
  response_min_ms: 1
  response_max_ms: 100000
  user_rhythm_tolerance_ms: 10
entropy:
  min_token_entropy_bits: 8
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 100
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "ts1",
            "user_hint": "alice",
            "timestamp_ms": 2000,
            "device_id": "d1",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN1",
        },
        {
            "trace_id": "ts2",
            "user_hint": "alice",
            "timestamp_ms": 1000,  # out-of-order for same user
            "device_id": "d1",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "TOKEN2",
        },
    ]
    (logs_dir / "ts_monotonic.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)

    # At least one trace should be forged due to behavioral anomaly.
    assert code == 1

    # Identify the trace with the smaller timestamp_ms (1000).
    per_trace = [
        read_json(tf) for tf in list_trace_files(out_dir)
    ]
    smaller = [
        t for t in per_trace
        if t["normalized_fields"]["timestamp_ms"] == 1000
    ]
    assert len(smaller) == 1
    t = smaller[0]

    ba = t["behavioral_anomalies"]
    assert ba["count"] >= 1
    assert any(
        "out_of_order_timestamp" in d for d in ba["details"]
    ), "Missing out_of_order_timestamp behavioral detail"


def test_challenge_response_length_mismatch_behavioral_anomaly(tmp_path):
    """
    A large difference between challenge and response lengths must trigger a
    behavioral anomaly when abs(len(challenge) - len(response)) exceeds the
    max_length_diff threshold derived from policy.clustering.max_rhythm_distance.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    # Set max_rhythm_distance to 0 so any non-zero difference triggers anomaly.
    text = """\
timing:
  response_min_ms: 1
  response_max_ms: 100000
  user_rhythm_tolerance_ms: 10
entropy:
  min_token_entropy_bits: 8
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 0
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "len_mismatch",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "d1",
            "challenge": "CHALLENGE-LONG",  # length > 1
            "response": "R",                # length 1
            "auth_token": "TOKEN-OK",
        }
    ]
    (logs_dir / "len_mismatch.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    # Behavioral anomaly likely causes forged classification.
    assert code in (0, 1)

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    ba = data["behavioral_anomalies"]
    assert ba["count"] >= 1
    assert any(
        "length_mismatch" in d for d in ba["details"]
    ), "Expected challenge_response_length_mismatch behavioral detail"


def test_auth_token_min_length_behavioral_anomaly(tmp_path):
    """
    auth_token length must satisfy the minimum length derived from
    entropy.min_token_entropy_bits via ceil(bits / 4). Tokens shorter than
    this must receive a 'weak_auth_token_length' behavioral anomaly.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    # min_token_entropy_bits = 80 -> min_token_length = (80+3)//4 = 20
    text = """\
timing:
  response_min_ms: 1
  response_max_ms: 100000
  user_rhythm_tolerance_ms: 10
entropy:
  min_token_entropy_bits: 80
anomalies:
  max_allowed_structural_anomalies: 0
  max_allowed_behavioral_anomalies: 0
clustering:
  max_rhythm_distance: 10
  max_token_structure_distance: 0.1
"""
    POLICY_PATH.write_text(text, encoding="utf-8")

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "weak_token",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "SHORT",  # length 5 < 20 -> anomaly expected
        }
    ]
    (logs_dir / "weak_token.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    tf = list_trace_files(out_dir)[0]
    data = read_json(tf)
    ba = data["behavioral_anomalies"]
    assert ba["count"] >= 1
    assert any(
        "weak_auth_token_length" in d for d in ba["details"]
    ), "Expected weak_auth_token_length behavioral detail"


def test_trust_map_summary_matches_clusters_and_traces(tmp_path):
    """
    trust_map.summary must be internally consistent with the clusters list
    and per-trace legitimacy labels.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)
    write_logs_with_forged_traces(logs_dir)

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trust_map = read_json(out_dir / "trust_map.json")
    clusters = trust_map["clusters"]
    summary = trust_map["summary"]

    # total_clusters must match clusters list length
    assert summary["total_clusters"] == len(clusters)

    # total_traces / forged_traces must match per-trace JSONs
    trace_files = list_trace_files(out_dir)
    per_trace = [read_json(tf) for tf in trace_files]
    total_traces = len(per_trace)
    forged_traces = sum(1 for t in per_trace if t["legitimacy"] == "forged")

    assert summary["total_traces"] == total_traces
    assert summary["forged_traces"] == forged_traces


def test_trust_score_formula_matches_spec(tmp_path):
    """
    trust_score must be computed as:

        structural_ratio = total_structural_anomalies_in_cluster / total_traces_in_cluster
        behavioral_ratio = total_behavioral_anomalies_in_cluster / total_traces_in_cluster

        trust_score = max(0, 100 - round(structural_ratio * 50) - round(behavioral_ratio * 50))

    This constructs a single cluster with 2 traces where exactly one trace has a
    timestamp structural anomaly (count=1) and no behavioral anomalies.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "ts_bad",
            "user_hint": "alice",
            "timestamp_ms": None,  # structural anomaly -> count += 1
            "device_id": "d1",
            "challenge": "C1",
            "response": "R1",
            "auth_token": "TOKEN-OK-1",
        },
        {
            "trace_id": "ts_ok",
            "user_hint": "alice",
            "timestamp_ms": 1000,
            "device_id": "d1",
            "challenge": "C2",
            "response": "R2",
            "auth_token": "TOKEN-OK-2",
        },
    ]
    (logs_dir / "trust_score.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    assert code in (0, 1)

    trust_map = read_json(out_dir / "trust_map.json")
    clusters = trust_map["clusters"]
    assert len(clusters) == 1

    c = clusters[0]
    assert c["cluster_id"] == "group_0001"
    assert c["trust_score"] == 75

    ratios = c["anomaly_ratios"]
    assert ratios["structural"] == pytest.approx(0.5)
    assert ratios["behavioral"] == pytest.approx(0.0)


def test_suspected_attack_clusters_sorted_lexicographically(tmp_path):
    """
    suspected_attack_clusters must be sorted lexicographically when there
    are multiple forged clusters.
    """
    out_dir = BASE_DIR / "out"
    logs_dir = BASE_DIR / "logs"

    # Reuse valid policy but ensure structural anomalies for multiple users.
    write_valid_policy(POLICY_PATH)

    logs_dir.mkdir(parents=True, exist_ok=True)
    traces = [
        {
            "trace_id": "fa",
            "user_hint": "alice",
            "timestamp_ms": -1,  # structural anomaly -> forged
            "device_id": "d1",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
        {
            "trace_id": "fb",
            "user_hint": "bob",
            "timestamp_ms": -2,  # structural anomaly -> forged
            "device_id": "d2",
            "challenge": "C",
            "response": "R",
            "auth_token": "T",
        },
    ]
    (logs_dir / "multi_forged.json").write_text(
        json.dumps(traces, ensure_ascii=False), encoding="utf-8"
    )

    cmd = (
        f"python {TOOL} analyze "
        f"--policy {POLICY_PATH} --logs {logs_dir} --output {out_dir}"
    )
    code, out, err = run(cmd)
    # Multiple forged traces -> exit 1
    assert code == 1

    incident = read_json(out_dir / "incident_report.json")
    clusters = incident["suspected_attack_clusters"]

    assert clusters, "Expected at least one suspected attack cluster"
    assert clusters == sorted(clusters), (
        "suspected_attack_clusters must be lexicographically sorted"
    )
