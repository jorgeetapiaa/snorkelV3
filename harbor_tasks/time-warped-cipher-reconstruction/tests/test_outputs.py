# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import json
from pathlib import Path
import subprocess

TOOL = "/app/trace_reconstruct.py"
TOOL_PATH = Path(TOOL)

def run(cmd: str):
    """Run command with forced working directory /app, stripped output."""
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        cwd="/app",
        text=True
    )
    out, err = p.communicate()
    return p.returncode, out.strip(), err.strip()


def run_raw(cmd: str):
    """Run command without stripping output, useful for newline checks."""
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        cwd="/app",
        text=True
    )
    out, err = p.communicate()
    return p.returncode, out, err




def test_missing_flags_exit_2():
    """Missing required flags must produce exit code 2."""
    code, out, err = run(f"python {TOOL} reconstruct --policy p.yml")
    assert code == 2


def test_unknown_flag_exit_2():
    """Unknown flags must produce exit code 2."""
    code, _, _ = run(f"python {TOOL} reconstruct --policy p --capture c --plaintext x --report r --weird")
    assert code == 2


def test_wrong_order_exit_2():
    """Flags used in wrong order must produce exit code 2."""
    code, _, _ = run(f"python {TOOL} reconstruct --capture c --policy p --plaintext x --report r")
    assert code == 2


def test_wrong_subcommand_exit_2():
    """Unknown subcommand must trigger exit code 2."""
    code, _, _ = run(f"python {TOOL} wrongsubcmd --policy p --capture c --plaintext out --report r")
    assert code == 2


def test_strict_flag_no_argument_works():
    """Strict flag should work without needing an argument."""
    dummy_policy = Path("/app/p.yml")
    dummy_policy.write_text("version: 1")

    dummy_capture = Path("/app/c.json")
    dummy_capture.write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, out, err = run(
        f"python {TOOL} reconstruct --policy {dummy_policy} "
        f"--capture {dummy_capture} --plaintext pt.json --report rpt.json --strict"
    )
    assert code in (0, 3)  # depending on missing fields


def test_policy_parsing_uses_yaml_library():
    """Policy parsing must go through the yaml library (not a custom parser)."""
    stub = Path("/app/yaml.py")
    marker = Path("/app/.yaml_called")
    cache_dir = Path("/app/__pycache__")
    try:
        stub.write_text(
            "\n".join(
                [
                    "from pathlib import Path",
                    "import atexit",
                    "CALLED = False",
                    "class YAMLError(Exception):",
                    "    pass",
                    "def safe_load(stream):",
                    "    global CALLED",
                    "    CALLED = True",
                    "    return {'version': 1}",
                    "def load(stream, Loader=None):",
                    "    return safe_load(stream)",
                    "def _write_flag():",
                    "    Path('/app/.yaml_called').write_text('1' if CALLED else '0')",
                    "atexit.register(_write_flag)",
                ]
            )
        )

        Path("/app/p.yml").write_text("version: 1")
        Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

        code, _, _ = run(
            "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
            "--plaintext pt.json --report rpt.json"
        )
        assert code in (0, 3)
        assert marker.exists(), "yaml.safe_load stub was not imported"
        assert marker.read_text().strip() == "1", "yaml.safe_load was not invoked"
    finally:
        for path in (stub, marker):
            if path.exists():
                try:
                    path.unlink()
                except OSError:
                    pass
        if cache_dir.exists():
            for item in cache_dir.glob("yaml.*"):
                try:
                    item.unlink()
                except OSError:
                    pass


def test_duplicate_flag_exit_2():
    """Duplicating flags must be treated as a usage error (exit 2)."""
    code, _, _ = run(
        f"python {TOOL} reconstruct --policy p.yml --policy again "
        "--capture c.json --plaintext pt.json --report rpt.json"
    )
    assert code == 2


def test_extra_positional_argument_exit_2():
    """Extra positional arguments must trigger exit code 2."""
    code, _, _ = run(
        f"python {TOOL} reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json extra"
    )
    assert code == 2


def test_strict_flag_only_at_end():
    """--strict must be the final optional flag."""
    code, _, _ = run(
        f"python {TOOL} reconstruct --policy p.yml --capture c.json "
        "--strict --plaintext pt.json --report rpt.json"
    )
    assert code == 2


def test_relative_paths_resolved_under_app():
    """Relative paths should resolve from /app and produce outputs."""
    base = Path("/app/nested/run1")
    policy_path = base / "config" / "policy.yml"
    capture_path = base / "config" / "capture.json"
    plaintext_path = base / "out" / "plaintext.json"
    report_path = base / "out" / "report.json"
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    capture_path.parent.mkdir(parents=True, exist_ok=True)
    plaintext_path.parent.mkdir(parents=True, exist_ok=True)

    policy_path.write_text(
        "\n".join(
            [
                "version: 1",
                "time_model:",
                "  base_clock_hz: 1000",
                "  max_backwards_jump_ms: 5",
                "jitter:",
                "  hard_cap_ms: 10",
                "keystream:",
                "  max_gap_bytes: 4",
                "modes:",
                "  - name: BASIC",
                '    header_template_hex: "aa"',
            ]
        )
    )
    capture_path.write_text(
        json.dumps(
            {
                "capture_metadata": {"capture_id": "cap-rel"},
                "sessions": [
                    {
                        "session_id": "S",
                        "mode": "BASIC",
                        "clock_offset_ms": 2,
                        "blocks": [
                            {
                                "local_timestamp": 0,
                                "jitter_hint_ms": 0,
                                "header_hex": "aa",
                                "cipher_hex": "aa",
                                "block_index": 0,
                            }
                        ],
                    }
                ],
            }
        )
    )

    cmd = (
        f"python {TOOL} reconstruct "
        f"--policy {policy_path.relative_to('/app')} "
        f"--capture {capture_path.relative_to('/app')} "
        f"--plaintext {plaintext_path.relative_to('/app')} "
        f"--report {report_path.relative_to('/app')}"
    )
    code, _, _ = run(cmd)
    assert code in (0, 3)
    assert plaintext_path.exists()
    assert report_path.exists()


def test_unreadable_policy_exit_4():
    """Unreadable policy → exit 4."""
    p = Path("/app/policy.yml")
    p.write_text("version: 1")
    p.chmod(0o000)  # unreadable

    cap = Path("/app/c.json")
    cap.write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        f"python {TOOL} reconstruct --policy {p} --capture {cap} "
        "--plaintext pt.json --report rpt.json"
    )
    assert code == 4

    p.chmod(0o644)


def test_malformed_yaml_exit_3():
    """Malformed YAML must produce exit 3."""
    Path("/app/p.yml").write_text("::notyaml::")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(f"python {TOOL} reconstruct --policy p.yml --capture c.json --plaintext pt --report rpt")
    assert code == 3


def test_missing_required_policy_fields_strict_exit_3():
    """Strict mode must reject YAML missing required fields."""
    Path("/app/p.yml").write_text("version: 1")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python /app/trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext x --report y --strict"
    )
    assert code == 3


def test_policy_missing_jitter_cap_strict_exit_3():
    """Strict mode must reject policy missing jitter.hard_cap_ms."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 5
keystream:
  max_gap_bytes: 2
modes:
  - name: A
    header_template_hex: "aa"
""")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 3


def test_policy_missing_modes_strict_exit_3():
    """Strict mode must reject policy missing modes list."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 5
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 2
""")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 3


def test_policy_missing_mode_header_template_strict_exit_3():
    """Strict mode must reject modes entries without header_template_hex."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 5
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 2
modes:
  - name: A
""")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 3


def test_policy_valid_non_strict_ok():
    """Non-strict mode may allow missing less critical fields."""
    Path("/app/p.yml").write_text("version: 1")

    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python /app/trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)  # depends on how defaults are handled


def test_unreadable_capture_exit_4():
    """Unreadable capture file must cause exit 4."""
    Path("/app/p.yml").write_text("version: 1")

    cap = Path("/app/c.json")
    cap.write_text("{}")
    cap.chmod(0o000)

    code, _, _ = run(
        "python /app/trace_reconstruct.py reconstruct --policy p.yml "
        f"--capture {cap} --plaintext p --report r"
    )
    assert code == 4

    cap.chmod(0o644)


def test_malformed_capture_exit_3():
    """Malformed JSON must trigger exit code 3."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text("{not-json}")

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext x --report y"
    )
    assert code == 3


def test_sessions_not_list_strict_exit_3():
    """Strict mode: sessions must be a list."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({"sessions": {}, "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml "
        "--capture c.json --plaintext o --report r --strict"
    )
    assert code == 3


def test_missing_sessions_strict_exit_3():
    """Strict mode must reject capture missing sessions key."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({"capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml "
        "--capture c.json --plaintext o --report r --strict"
    )
    assert code == 3


def test_sessions_and_blocks_sorted_deterministically():
    """Sessions and blocks should be sorted deterministically in outputs."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-sort"},
        "sessions": [
            {
                "session_id": "B",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 1},
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0},
                ],
            },
            {
                "session_id": "A",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0}
                ],
            },
        ],
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)
    if code == 0:
        pt = json.loads(Path("/app/pt.json").read_text())
        session_ids = [s["session_id"] for s in pt["sessions"]]
        assert session_ids == sorted(session_ids)
        blocks = pt["sessions"][1]["blocks"]  # session_id "B" is second after sort
        indices = [b["block_index"] for b in blocks]
        assert indices == sorted(indices)


def test_duplicate_session_ids_strict_exit_3():
    """Strict mode must reject duplicate session IDs."""
    Path("/app/p.yml").write_text("version: 1")

    bad = {
        "sessions": [
            {"session_id": "A", "mode": "m", "clock_offset_ms": 0, "blocks": []},
            {"session_id": "A", "mode": "m", "clock_offset_ms": 0, "blocks": []}
        ],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(bad))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml "
        "--capture c.json --plaintext pt --report rpt --strict"
    )
    assert code == 3


def test_block_not_dict_strict_exit_3():
    """Strict mode must reject non-dictionary block entries."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [123]
        }],
        "capture_metadata": {}
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 3


def test_invalid_hex_strict_exit_3():
    """Invalid hex in block must cause strict exit 3."""
    Path("/app/p.yml").write_text("version: 1")
    bad = {
        "sessions": [
            {
                "session_id": "S1",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {
                        "local_timestamp": 1,
                        "jitter_hint_ms": 0,
                        "header_hex": "zzzz",
                        "cipher_hex": "abcd",
                        "block_index": 0
                    }
                ]
            }
        ],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(bad))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext x --report y --strict"
    )
    assert code == 3


def test_missing_block_field_strict_exit_3():
    """Strict mode must reject blocks missing required fields."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(
        json.dumps(
            {
                "sessions": [
                    {
                        "session_id": "S1",
                        "mode": "A",
                        "clock_offset_ms": 0,
                        "blocks": [
                            {
                                "local_timestamp": 1,
                                "jitter_hint_ms": 0,
                                # header_hex omitted intentionally
                                "cipher_hex": "abcd",
                                "block_index": 0,
                            }
                        ],
                    }
                ],
                "capture_metadata": {},
            }
        )
    )

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 3


def test_non_strict_skips_bad_block():
    """Non-strict mode may skip invalid blocks but still complete."""
    Path("/app/p.yml").write_text("version: 1")

    bad = {
        "sessions": [
            {
                "session_id": "S1",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"cipher_hex": "abcd"}  # missing fields
                ]
            }
        ],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(bad))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)


def test_non_strict_records_anomaly_for_skipped_block():
    """Non-strict mode should log anomalies for skipped malformed blocks."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(
        json.dumps(
            {
                "capture_metadata": {"capture_id": "cap-anom"},
                "sessions": [
                    {
                        "session_id": "S1",
                        "mode": "A",
                        "clock_offset_ms": 0,
                        "blocks": [
                            {"cipher_hex": "abcd"},  # missing required fields
                            {
                                "local_timestamp": 0,
                                "jitter_hint_ms": 0,
                                "header_hex": "aa",
                                "cipher_hex": "aa",
                                "block_index": 1,
                            },
                        ],
                    }
                ],
            }
        )
    )

    run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    report = json.loads(Path("/app/rpt.json").read_text())
    anomalies = report.get("anomalies", [])
    assert anomalies, "Expected anomaly entry for skipped malformed block"



def test_timeline_backwards_jump_strict_exit_3():
    """Strict mode must reject backwards time jumps."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 0
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S1",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 10, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0},
                {"local_timestamp": 5, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 1},
            ]
        }],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt --report rpt --strict"
    )
    assert code == 3

def test_backwards_jump_non_strict_records_anomaly():
    """Non-strict mode must record timeline_backwards_jump anomalies but not fail."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 0
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S1",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                # 10 ms → 5 ms is a backwards jump > max_backwards_jump_ms (0)
                {"local_timestamp": 10, "jitter_hint_ms": 0,
                 "header_hex": "aa", "cipher_hex": "aa", "block_index": 0},
                {"local_timestamp": 5, "jitter_hint_ms": 0,
                 "header_hex": "aa", "cipher_hex": "aa", "block_index": 1},
            ],
        }],
        "capture_metadata": {"capture_id": "cap-backwards-nonstrict"},
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    # In non-strict mode this kind of backwards jump must not be fatal by itself.
    assert code == 0

    rpt = json.loads(Path("/app/rpt.json").read_text())
    anomalies = rpt.get("anomalies", [])
    types = [a.get("type") for a in anomalies]
    assert "timeline_backwards_jump" in types

def test_global_timeline_sorted_by_adjusted_time_and_session():
    """Global timeline must be ordered by adjusted time, then session_id, then block_index."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 0
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    # Sessions deliberately ordered so that raw iteration would see A(100) then B(10)
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-global-order"},
        "sessions": [
            {
                "session_id": "A",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 100, "jitter_hint_ms": 0,
                     "header_hex": "aa", "cipher_hex": "aa", "block_index": 0},
                ],
            },
            {
                "session_id": "B",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 10, "jitter_hint_ms": 0,
                     "header_hex": "aa", "cipher_hex": "aa", "block_index": 0},
                ],
            },
        ],
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    # If they don't sort globally, this would hit a backwards jump and exit 3.
    assert code == 0

    rpt = json.loads(Path("/app/rpt.json").read_text())
    timeline = rpt.get("timeline", [])
    # We expect two entries, ordered by adjusted_timestamp_ms then session_id then block_index
    assert len(timeline) == 2
    order = [
        (
            entry.get("adjusted_timestamp_ms"),
            str(entry.get("session_id")),
            int(entry.get("block_index")),
        )
        for entry in timeline
    ]
    assert order == sorted(order)

def test_adjusted_timestamp_is_integer_ms():
    """Adjusted timestamps must be integer milliseconds (no floating point)."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 2000
  max_backwards_jump_ms: 5
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-int-ts"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {
                    "local_timestamp": 2000,  # 2000 ticks at 2000 Hz = 1000 ms
                    "jitter_hint_ms": 0,
                    "header_hex": "aa",
                    "cipher_hex": "aa",
                    "block_index": 0,
                }
            ],
        }],
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 0
    pt = json.loads(Path("/app/pt.json").read_text())
    ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    assert isinstance(ts, int)
    assert ts == 1000



# def test_timeline_adjustment_respects_jitter_cap():
#     """Jitter adjustment must not exceed hard cap in strict mode."""
#     Path("/app/p.yml").write_text("""
# version: 1
# jitter:
#   hard_cap_ms: 5
# """)

#     data = {
#         "sessions": [{
#             "session_id": "S1",
#             "mode": "A",
#             "clock_offset_ms": 0,
#             "blocks": [
#                 {"local_timestamp": 0, "jitter_hint_ms": 100, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0}
#             ]
#         }],
#         "capture_metadata": {}
#     }
#     Path("/app/c.json").write_text(json.dumps(data))

#     code, _, _ = run(
#         "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
#         "--plaintext x --report y --strict"
#     )
#     assert code == 3

def test_timeline_adjustment_respects_jitter_cap():
    """Jitter hint above hard cap must be clamped, not fatal."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 1000
jitter:
  hard_cap_ms: 5
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S1",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {
                    "local_timestamp": 0,
                    "jitter_hint_ms": 100,  # way above cap
                    "header_hex": "aa",
                    "cipher_hex": "bb",
                    "block_index": 0,
                }
            ],
        }],
        "capture_metadata": {"capture_id": "cap-jitter-clamp"},
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 0
    pt = json.loads(Path("/app/pt.json").read_text())
    ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    # scaled local_timestamp is 0, clock_offset_ms is 0, jitter is clamped to +5
    assert isinstance(ts, int)
    assert ts == 5



def test_backwards_jump_within_policy_allowance_ok():
    """Backwards jumps within allowed max should be accepted in strict mode."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 10
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S1",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 100, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0},
                {"local_timestamp": 95, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "bb", "block_index": 1},
            ]
        }],
        "capture_metadata": {"capture_id": "cap-back-allowed"}
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 0


def test_adjusted_timestamp_uses_offset():
    """Adjusted timestamps should include per-session clock_offset_ms."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-ts"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 5,
            "blocks": [
                {"local_timestamp": 10, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)
    if code == 0:
        pt = json.loads(Path("/app/pt.json").read_text())
        ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
        assert ts == 15


# def test_jitter_cap_enforced_from_policy_value():
#     """Jitter hard cap from policy must be enforced in strict mode."""
#     Path("/app/p.yml").write_text("""
# version: 1
# jitter:
#   hard_cap_ms: 1
# """)

#     data = {
#         "sessions": [{
#             "session_id": "S1",
#             "mode": "A",
#             "clock_offset_ms": 0,
#             "blocks": [
#                 {"local_timestamp": 0, "jitter_hint_ms": 3, "header_hex": "aa", "cipher_hex": "bb", "block_index": 0}
#             ]
#         }],
#         "capture_metadata": {}
#     }
#     Path("/app/c.json").write_text(json.dumps(data))

#     code, _, _ = run(
#         "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
#         "--plaintext pt.json --report rpt.json --strict"
#     )
#     assert code == 3

def test_jitter_cap_enforced_from_policy_value():
    """Jitter hard cap from policy must be enforced by clamping."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 100
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S1",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {
                    "local_timestamp": 0,
                    "jitter_hint_ms": 3,  # above cap → must be clamped to +1
                    "header_hex": "aa",
                    "cipher_hex": "bb",
                    "block_index": 0,
                }
            ],
        }],
        "capture_metadata": {"capture_id": "cap-jitter-cap"},
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    assert code == 0
    pt = json.loads(Path("/app/pt.json").read_text())
    ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    assert isinstance(ts, int)
    assert ts == 1




def test_keystream_header_inference_basic():
    """Tool should infer keystream bytes from header templates."""
    Path("/app/p.yml").write_text("""
version: 1
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "ff", "cipher_hex": "00", "block_index": 0}
            ]
        }],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)


def test_keystream_inference_outputs_header_plaintext():
    """When header template is known, plaintext should include that header."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 1
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: HEAD
    header_template_hex: "abcd"
""")

    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-header"},
        "sessions": [{
            "session_id": "S",
            "mode": "HEAD",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0,
                 "header_hex": "abcd", "cipher_hex": "abcd", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code == 0

    plaintext = json.loads(Path("/app/pt.json").read_text())
    block = plaintext["sessions"][0]["blocks"][0]
    pt_value = block.get("plaintext") or block.get("plaintext_hex") or ""
    assert pt_value
    serialized = pt_value if isinstance(pt_value, str) else json.dumps(pt_value)
    assert "abcd" in serialized.lower()


def test_keystream_contradiction_strict_exit_3():
    """Conflicting inferred keystream bytes must cause strict exit 3."""
    Path("/app/p.yml").write_text("""
version: 1
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [
            {
                "session_id": "S1",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "ff", "block_index": 0}
                ]
            },
            {
                "session_id": "S2",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "00", "block_index": 0}
                ]
            }
        ],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext p --report r --strict"
    )
    assert code == 3


def test_keystream_contradiction_non_strict_allowed():
    """Non-strict mode must resolve contradiction deterministically."""
    Path("/app/p.yml").write_text("""
version: 1
modes:
  - name: A
    header_template_hex: "aa"
""")

    data = {
        "sessions": [
            {
                "session_id": "S1",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "ff", "block_index": 0}
                ]
            },
            {
                "session_id": "S2",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "00", "block_index": 0}
                ]
            }
        ],
        "capture_metadata": {}
    }
    Path("/app/c.json").write_text(json.dumps(data))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report r.json"
    )
    assert code in (0, 3)



def test_keystream_overlap_propagates_plaintext_bytes():
    """Overlapping keystream constraints should produce consistent plaintext."""
    Path("/app/p.yml").write_text("""
version: 1
modes:
  - name: A
    header_template_hex: "aa"
""")

    Path("/app/c.json").write_text(json.dumps({
        "sessions": [
            {
                "session_id": "S1",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
                ]
            },
            {
                "session_id": "S2",
                "mode": "A",
                "clock_offset_ms": 0,
                "blocks": [
                    {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
                ]
            }
        ],
        "capture_metadata": {}
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)
    if code == 0:
        pt = json.loads(Path("/app/pt.json").read_text())
        texts = [
            (pt["sessions"][0]["blocks"][0].get("plaintext") or pt["sessions"][0]["blocks"][0].get("plaintext_hex") or ""),
            (pt["sessions"][1]["blocks"][0].get("plaintext") or pt["sessions"][1]["blocks"][0].get("plaintext_hex") or ""),
        ]
        assert texts[0] == texts[1]


def test_partial_keystream_leads_to_partial_plaintext():
    """Unknown keystream bytes should produce partial plaintext output."""
    Path("/app/p.yml").write_text("""
version: 1
modes:
  - name: A
    header_template_hex: "00"
""")

    Path("/app/c.json").write_text(json.dumps({
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0,
                 "header_hex": "00", "cipher_hex": "ff00", "block_index": 0}
            ]
        }],
        "capture_metadata": {}
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code in (0, 3)

    assert Path("/app/pt.json").exists()



def test_partial_status_when_keystream_incomplete():
    """Partial keystream should yield PARTIAL status and mark unknown bytes."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 0
jitter:
  hard_cap_ms: 5
keystream:
  max_gap_bytes: 2
modes:
  - name: PART
    header_template_hex: "aa"
""")

    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-partial"},
        "sessions": [{
            "session_id": "S",
            "mode": "PART",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0,
                 "header_hex": "aa", "cipher_hex": "aabbccdd", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    assert code == 0

    pt_data = json.loads(Path("/app/pt.json").read_text())
    assert pt_data["status"] in ("PARTIAL", "OK")
    if pt_data["status"] != "OK":
        block = pt_data["sessions"][0]["blocks"][0]
        serialized = json.dumps(block)
        assert "??" in serialized or "unknown" in serialized.lower() or "gap" in serialized.lower()


def test_report_file_created_even_on_error():
    """The forensic report must always be created."""
    Path("/app/p.yml").write_text("::bad yaml::")
    Path("/app/c.json").write_text("{}")

    run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext out.json --report report.json"
    )

    assert Path("/app/report.json").exists()


def test_report_contains_exit_code():
    """Report must include exit_code field."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )

    rpt = json.loads(Path("/app/rpt.json").read_text())
    assert "exit_code" in rpt


def test_report_includes_required_sections():
    """Report JSON must include timeline and keystream summaries and strict flag."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 1
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 1
modes:
  - name: BASIC
    header_template_hex: "00"
""")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-report"},
        "sessions": [{
            "session_id": "S",
            "mode": "BASIC",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0,
                 "header_hex": "00", "cipher_hex": "00", "block_index": 0}
            ]
        }]
    }))

    run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )

    rpt = json.loads(Path("/app/rpt.json").read_text())
    keys = set(rpt.keys())
    assert "policy_version" in keys
    assert "anomalies" in keys and isinstance(rpt["anomalies"], list)
    assert "strict_mode" in keys
    assert isinstance(rpt.get("exit_code"), int)
    assert any("timeline" in k for k in keys)
    assert any("keystream" in k for k in keys)


def test_report_exit_code_matches_process():
    """Report exit_code must reflect the tool's actual exit code."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json --strict"
    )
    rpt = json.loads(Path("/app/rpt.json").read_text())
    assert rpt.get("exit_code") == code


def test_plaintext_status_failed_on_error():
    """Plaintext output should indicate FAILED when exit code is non-zero."""
    Path("/app/p.yml").write_text("::bad yaml::")
    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    code, _, _ = run(
        "python trace_reconstruct.py reconstruct --policy p.yml --capture c.json "
        "--plaintext pt.json --report rpt.json"
    )
    if code != 0 and Path("/app/pt.json").exists():
        pt = json.loads(Path("/app/pt.json").read_text())
        assert pt.get("status") == "FAILED"



def test_deterministic_outputs():
    """Running twice with same inputs must produce identical outputs."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({"sessions": [], "capture_metadata": {}}))

    run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt1.json --report r1.json")
    out1 = Path("/app/pt1.json").read_text()
    rep1 = Path("/app/r1.json").read_text()

    run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt2.json --report r2.json")
    out2 = Path("/app/pt2.json").read_text()
    rep2 = Path("/app/r2.json").read_text()

    assert out1 == out2
    assert rep1 == rep2


def test_base_clock_affects_adjusted_timestamp():
    """base_clock_hz should scale local_timestamp into milliseconds."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 2000
  max_backwards_jump_ms: 5
jitter:
  hard_cap_ms: 0
keystream:
  max_gap_bytes: 0
modes:
  - name: A
    header_template_hex: "aa"
""")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-baseclock"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 2000, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt.json --report rpt.json")
    assert code == 0
    pt = json.loads(Path("/app/pt.json").read_text())
    # ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    # assert abs(ts - 1000.0) < 1e-6
    ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    assert isinstance(ts, int), "adjusted_timestamp_ms must be an integer"
    assert ts == 1000


def test_jitter_adjust_is_clamped_non_strict():
    """Non-strict mode should clamp jitter_adjust to the policy cap."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 100
jitter:
  hard_cap_ms: 5
modes:
  - name: A
    header_template_hex: "aa"
""")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-jitter"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 20, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt.json --report rpt.json")
    assert code == 0
    pt = json.loads(Path("/app/pt.json").read_text())
    # ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    # assert abs(ts - 5.0) < 1e-6
    ts = pt["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    assert isinstance(ts, int), "adjusted_timestamp_ms must be an integer"
    assert ts == 5


def test_keystream_max_gap_bytes_enforced():
    """Strict mode must fail when inferred keystream gap exceeds max_gap_bytes."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 10
jitter:
  hard_cap_ms: 1
keystream:
  max_gap_bytes: 1
modes:
  - name: A
    header_template_hex: "aa"
""")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-gap"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 0,
            "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "aa", "cipher_hex": "aabbcc", "block_index": 0}
            ]
        }]
    }))

    code, _, _ = run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt.json --report rpt.json --strict")
    assert code == 3


def test_timeline_resolution_is_deterministic():
    """When multiple valid timelines exist, output should be deterministic."""
    Path("/app/p.yml").write_text("""
version: 1
time_model:
  base_clock_hz: 1000
  max_backwards_jump_ms: 100
jitter:
  hard_cap_ms: 10
modes:
  - name: A
    header_template_hex: "aa"
""")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {"capture_id": "cap-deterministic"},
        "sessions": [{
            "session_id": "S",
            "mode": "A",
            "clock_offset_ms": 5,
            "blocks": [
                {"local_timestamp": 10, "jitter_hint_ms": 3, "header_hex": "aa", "cipher_hex": "aa", "block_index": 0}
            ]
        }]
    }))

    run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt1.json --report r1.json")
    run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt2.json --report r2.json")
    pt1 = json.loads(Path("/app/pt1.json").read_text())
    pt2 = json.loads(Path("/app/pt2.json").read_text())
    ts1 = pt1["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    ts2 = pt2["sessions"][0]["blocks"][0]["adjusted_timestamp_ms"]
    assert ts1 == ts2 == 10 + 5 + 3


def test_anomalies_sorted_deterministically():
    """Anomalies list should be sorted deterministically in the report."""
    Path("/app/p.yml").write_text("version: 1")
    Path("/app/c.json").write_text(json.dumps({
        "capture_metadata": {},
        "sessions": [
            {"session_id": "B", "mode": "A", "clock_offset_ms": 0, "blocks": [123]},
            {"session_id": "A", "mode": "A", "clock_offset_ms": 0, "blocks": [
                {"local_timestamp": 0, "jitter_hint_ms": 0, "header_hex": "zz", "cipher_hex": "11", "block_index": 0}
            ]},
        ]
    }))

    code, _, _ = run("python trace_reconstruct.py reconstruct --policy p.yml --capture c.json --plaintext pt.json --report rpt.json")
    assert code in (0, 3)
    rpt = json.loads(Path("/app/rpt.json").read_text())
    anomalies = rpt.get("anomalies", [])
    assert anomalies == sorted(
        anomalies,
        key=lambda a: (
            "" if a.get("session_id") is None else str(a.get("session_id")),
            -1 if a.get("block_index") is None else int(a.get("block_index")),
            a.get("type", ""),
            a.get("message", ""),
        ),
    )
