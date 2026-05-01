"""Verify the IPVS stuck-flow forensic answer.

The expected counts and timestamp are stored as SHA-256 digests of their
canonical string forms. Tests recompute the digest from the agent's answer
and compare. Agents cannot reverse the hash to extract the answer, so
ground-truth values do not appear in this file.
"""

import hashlib
import json
from pathlib import Path

# Each digest = sha256(f"{field_name}={canonical_int_value}").hexdigest()
ANSWER_DIGEST_STUCK_FLOWS = (
    "ac0d47de51ee6a536952c2d51c51759b77d7ef7d922e08e11df59ed9ac2f816a"
)
ANSWER_DIGEST_HARD_STUCK = (
    "c62cba41e131cb6a3606dda7e573f1c8b584f93b82a0f2c0a09a639cbc131251"
)
ANSWER_DIGEST_SOFT_STUCK = (
    "2a1899ba6dcfcc4d242da402fe14c3d4ea629803ca023d65335ea4a33f6af0d5"
)
ANSWER_DIGEST_LATEST_REFRESH = (
    "129f011061e043f8ff5ffce2cfd95ec71e66c6c73132e2fd38f2cb719c109302"
)


def _digest(field, value):
    return hashlib.sha256(f"{field}={value}".encode()).hexdigest()


def _load_answer():
    path = Path("/app/output/answer.json")
    assert path.exists(), f"Expected output file {path} does not exist"
    return json.loads(path.read_text())


# ── output presence ──────────────────────────────────────────────────────────


def test_answer_file_exists():
    """answer.json must be created at the path stated in instruction.md."""
    path = Path("/app/output/answer.json")
    assert path.exists(), f"Expected output file {path} does not exist"


def test_answer_file_is_json_object():
    """answer.json must contain a parseable JSON object at the top level."""
    answer = _load_answer()
    assert isinstance(answer, dict), (
        "answer.json must contain a JSON object at the top level"
    )


# ── schema ───────────────────────────────────────────────────────────────────


def test_answer_has_required_keys():
    """All four integer fields specified in instruction.md must be present."""
    answer = _load_answer()
    required = {
        "stuck_flows",
        "hard_stuck",
        "soft_stuck",
        "latest_refresh_packet_seconds",
    }
    missing = required - set(answer.keys())
    assert not missing, f"Missing keys in answer.json: {sorted(missing)}"


def test_answer_fields_are_integers():
    """All four answer keys must be integer values (not strings, floats, or booleans)."""
    answer = _load_answer()
    for key in (
        "stuck_flows",
        "hard_stuck",
        "soft_stuck",
        "latest_refresh_packet_seconds",
    ):
        value = answer.get(key)
        assert isinstance(value, int) and not isinstance(value, bool), (
            f"Field {key!r} must be an integer; got {type(value).__name__} ({value!r})"
        )


# ── correctness (hash-verified) ──────────────────────────────────────────────


def test_stuck_flows_count():
    """Total stuck-flow count must match the per-flow timer-delta classification."""
    answer = _load_answer()
    actual = answer["stuck_flows"]
    assert _digest("stuck_flows", actual) == ANSWER_DIGEST_STUCK_FLOWS, (
        f"stuck_flows is wrong; submitted value {actual} does not match the expected digest"
    )


def test_hard_stuck_count():
    """Stuck flows whose connection is still carrying live traffic must be classified correctly."""
    answer = _load_answer()
    actual = answer["hard_stuck"]
    assert _digest("hard_stuck", actual) == ANSWER_DIGEST_HARD_STUCK, (
        f"hard_stuck is wrong; submitted value {actual} does not match the expected digest"
    )


def test_soft_stuck_count():
    """Stuck flows whose connection should already be closed must be classified correctly."""
    answer = _load_answer()
    actual = answer["soft_stuck"]
    assert _digest("soft_stuck", actual) == ANSWER_DIGEST_SOFT_STUCK, (
        f"soft_stuck is wrong; submitted value {actual} does not match the expected digest"
    )


def test_classification_partition_consistent():
    """hard_stuck plus soft_stuck must equal stuck_flows (the schema rule from instruction.md)."""
    answer = _load_answer()
    assert answer["hard_stuck"] + answer["soft_stuck"] == answer["stuck_flows"], (
        "hard_stuck plus soft_stuck must equal stuck_flows"
    )


def test_latest_refresh_packet_timestamp():
    """Latest stuck-flow refresh packet, in seconds from the first snapshot, must be correct."""
    answer = _load_answer()
    actual = answer["latest_refresh_packet_seconds"]
    assert (
        _digest("latest_refresh_packet_seconds", actual) == ANSWER_DIGEST_LATEST_REFRESH
    ), (
        f"latest_refresh_packet_seconds is wrong; submitted value {actual} does not match the expected digest"
    )
