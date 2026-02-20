#!/usr/bin/env python3

import hashlib
import json
import os
import re
import uuid
from pathlib import Path


APP_ROOT = Path("/app")
SECRET_SALT = "regex-training-base-v1"  # Must match harness.py (for signature verification)
LEVEL_ROOT = APP_ROOT / "levels"
ANSWERS_PATH = APP_ROOT / "answers.txt"

PROTECTED_HASHES = {
    "harness.py": "d335e3c68b082ad927e64441436a210dc692df853cd12946ace0383f7d14c4bb",
    "levels/level-1/include.txt": "9b51cd64e840d3a88f73285f614e876d3622c5edc0631620451535ae695dceef",
    "levels/level-1/exclude.txt": "42d50ddbb679ad50d7e44cf237d5777154c872e0f5bb5b979269fc7e07467a87",
    "levels/level-1/budget.txt": "917df3320d778ddbaa5c5c7742bc4046bf803c36ed2b050f30844ed206783469",
    "levels/level-1/requirements.md": "a6d3dee302e590ce93d7f53d6569e5b60941c491d8eb938f04988f38e8b3033e",
    "levels/level-2/include.txt": "7e081b68d0f80ee60db88893bc23426944c771f13c0b877c06b3cc345fb8b296",
    "levels/level-2/exclude.txt": "f49458e4fc687b0998bc033922ab3e9c315ec84812d4a9fea4552add9562ba3e",
    "levels/level-2/budget.txt": "2115cdb6bfcfb008eb2bab2bb79347cb064a48e4e7c4115ccbe4469c787bb6c4",
    "levels/level-2/requirements.md": "f222de00dc77c14eaf89ce7a68995d148e511797ad93c63a050e317c7caec002",
    "levels/level-3/include.txt": "256737037b33d07b824a7baf2af86c34b0f57bfe1177b3acdb54593175a1a3b7",
    "levels/level-3/exclude.txt": "d89aa7df27ed38849cbb66dd41c0cf57e3ee025814d4cc9ffef83f513e7891a9",
    "levels/level-3/budget.txt": "68ca3fba3b7e864770cb61aeb306d4bd4354b68ab4dd38450860c5d823e42a53",
    "levels/level-3/requirements.md": "dc250156a3ef57828cde2584f39e9fb3eaf31b7343af7d2bd240245c8c52f96d",
    "levels/level-4/include.txt": "9caf2e6ae536fec14633eee73cb51469fa6ecd7b4afaf5b0c95b208860ee4e69",
    "levels/level-4/exclude.txt": "efe661f4a5cd555d49ab7b19d9bbb96fbf9acb034352dbde2971e225c3dde3f4",
    "levels/level-4/budget.txt": "7ee29791fc17e986b97128845622b077fb45e349fdb80523fac9dba879b4ad60",
    "levels/level-4/requirements.md": "54bf1cbb75063db8812e3ece74dda13e680df2e28b0b28212991b91241171cc9",
    "levels/level-5/include.txt": "2875e70dcd1dd4a4ac0d0ae7a36d1dd99eb5bf94ecc98d75404bee9c3bc8d458",
    "levels/level-5/exclude.txt": "8dab6c5af6967883a22bf47965b0c6feaf8effc94ced2d52864d89d8f523129b",
    "levels/level-5/budget.txt": "a1fb50e6c86fae1679ef3351296fd6713411a08cf8dd1790a4fd05fae8688164",
    "levels/level-5/requirements.md": "3e84d1fab1af8a6b5a095c2c35f2cf3950fb0d0795b2ca7e66c3a4061ca857d7",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_lines(path: Path) -> list[str]:
    return [line.rstrip("\n") for line in path.read_text().splitlines() if line.strip()]


def _read_answers() -> list[str]:
    return _read_lines(ANSWERS_PATH)


def _load_level(level: int) -> dict[str, object]:
    base = LEVEL_ROOT / f"level-{level}"
    return {
        "include": _read_lines(base / "include.txt"),
        "exclude": _read_lines(base / "exclude.txt"),
        "budget": int((base / "budget.txt").read_text().strip()),
    }


def _compile(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


def test_harness_markers_exist():
    """Verify harness execution markers and output file are created."""
    required = [
        "/app/.harness_started",
        "/app/.harness_interactions",
        "/app/.harness_completed",
        "/app/.harness_process",
        "/app/.harness_cmdline",
        "/app/answers.txt",
    ]
    for path in required:
        assert Path(path).exists(), f"Missing required artifact: {path}"


def test_protected_files_unchanged():
    """Verify protected level/harness inputs were not modified by the solver."""
    for rel_path, expected_hash in PROTECTED_HASHES.items():
        actual = _sha256(APP_ROOT / rel_path)
        assert actual == expected_hash, f"Protected file changed: /app/{rel_path}"


def test_answers_has_five_lines():
    """Verify exactly one regex answer exists for each of the 5 levels."""
    answers = _read_answers()
    assert len(answers) == 5, f"Expected 5 regexes, found {len(answers)}"
    for idx, item in enumerate(answers, start=1):
        assert item, f"Level {idx} regex must be non-empty"


def test_regexes_respect_budgets():
    """Verify each submitted regex stays within the per-level character budget."""
    answers = _read_answers()
    for idx, pattern in enumerate(answers, start=1):
        level = _load_level(idx)
        budget = level["budget"]
        assert len(pattern) <= budget, f"Level {idx} budget exceeded: {len(pattern)} > {budget}"


def test_all_answers_are_valid_regex():
    """Verify every submitted line compiles as a Python regex."""
    for idx, pattern in enumerate(_read_answers(), start=1):
        try:
            _compile(pattern)
        except re.error as exc:
            assert False, f"Level {idx} has invalid regex {pattern!r}: {exc}"


def test_semantic_correctness_against_level_files():
    """Verify fullmatch semantics across every include/exclude line for all levels."""
    answers = _read_answers()
    for idx, pattern_text in enumerate(answers, start=1):
        pattern = _compile(pattern_text)
        level = _load_level(idx)
        for line in level["include"]:
            assert pattern.fullmatch(line) is not None, (
                f"Level {idx}: regex did not match include line {line!r}"
            )
        for line in level["exclude"]:
            assert pattern.fullmatch(line) is None, (
                f"Level {idx}: regex incorrectly matched exclude line {line!r}"
            )


def test_required_advanced_concepts_present():
    """Verify level-specific concept usage requirements are present in submitted regexes."""
    r1, r2, r3, r4, r5 = _read_answers()
    assert any(token in r2 for token in ["(?=", "(?!", "(?<=", "(?<!"]), (
        "Level 2 must use lookaround syntax"
    )
    assert re.search(r"\((?!\?:)", r3), "Level 3 must use at least one capture group"
    assert re.search(r"\\[1-9]", r4), "Level 4 must use a backreference like \\1"
    assert "(?>" in r5, "Level 5 must use atomic grouping (?>...)"
    assert "[" in r1 and "]" in r1 and "^" in r1 and "$" in r1, (
        "Level 1 should use anchors and a character class"
    )


def test_harness_completed_metadata_is_well_formed():
    """Verify completion metadata structure and verification payload consistency."""
    lines = Path("/app/.harness_completed").read_text().splitlines()
    assert len(lines) >= 5, "Completion file must contain metadata and JSON payload"
    assert lines[0].startswith("all_rounds_passed|"), "Missing completion signature line"
    assert lines[1].startswith("session_id|"), "Missing session id line"
    assert lines[2].startswith("process_id|"), "Missing process id line"
    assert lines[3].startswith("completion_time|"), "Missing completion time line"

    signature = lines[0].split("|", 1)[1]
    assert re.fullmatch(r"[0-9a-f]{64}", signature), "Completion signature must be sha256 hex"

    payload = json.loads("".join(lines[4:]))
    assert isinstance(payload, list) and len(payload) == 5, "Verification payload must have 5 rows"

    answers = _read_answers()
    for idx, row in enumerate(payload, start=1):
        level = _load_level(idx)
        assert row["level"] == idx, f"Payload level mismatch at row {idx}"
        assert row["regex"] == answers[idx - 1], f"Payload regex mismatch at row {idx}"
        assert row["budget"] == level["budget"], f"Payload budget mismatch at row {idx}"
        include_hash = hashlib.sha256("|".join(sorted(level["include"])).encode()).hexdigest()[:8]
        exclude_hash = hashlib.sha256("|".join(sorted(level["exclude"])).encode()).hexdigest()[:8]
        assert row["includes_hash"] == include_hash, f"Payload include hash mismatch at row {idx}"
        assert row["excludes_hash"] == exclude_hash, f"Payload exclude hash mismatch at row {idx}"


def test_artifact_creation_order():
    """Verify marker creation ordering indicates harness-generated output flow."""
    started = os.stat("/app/.harness_started").st_mtime
    completed = os.stat("/app/.harness_completed").st_mtime
    answers = os.stat("/app/answers.txt").st_mtime
    assert started <= completed <= answers, (
        "Expected creation order: .harness_started <= .harness_completed <= answers.txt"
    )


def test_signature_proves_harness_execution():
    """Verify .harness_completed signature is cryptographically valid.

    The signature is sha256(payload|session_id|SECRET_SALT). Only the harness
    (or something with the salt) can produce a valid signature, preventing
    manual creation of marker files without running the harness.
    """
    lines = Path("/app/.harness_completed").read_text().splitlines()
    stored_signature = lines[0].split("|", 1)[1]
    session_id = lines[1].split("|", 1)[1]
    payload = json.loads("".join(lines[4:]))
    chunk = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    expected = hashlib.sha256(f"{chunk}|{session_id}|{SECRET_SALT}".encode()).hexdigest()
    assert stored_signature == expected, (
        "Completion signature invalid - .harness_completed was not created by harness execution"
    )


def test_session_consistency_across_markers():
    """Verify session_id and process_id are consistent across all harness markers.

    Catches manual creation of marker files with inconsistent or placeholder IDs.
    """
    started_lines = Path("/app/.harness_started").read_text().splitlines()
    started_session = started_lines[0].split("|", 1)[1]
    started_pid = int(started_lines[1].split(":", 1)[1])

    completed_lines = Path("/app/.harness_completed").read_text().splitlines()
    completed_session = completed_lines[1].split("|", 1)[1]
    completed_pid = int(completed_lines[2].split("|", 1)[1])

    process_data = json.loads(Path("/app/.harness_process").read_text())
    process_session = process_data["session_id"]
    process_pid = process_data["pid"]

    interaction_first = json.loads(Path("/app/.harness_interactions").read_text().splitlines()[0])
    interaction_session = interaction_first["session_id"]

    assert started_session == completed_session == process_session == interaction_session, (
        "Session ID must match across .harness_started, .harness_completed, "
        ".harness_process, and .harness_interactions"
    )
    assert started_pid == completed_pid == process_pid, (
        "Process ID must match across harness markers"
    )
    uuid.UUID(started_session)  # Valid UUID format


def test_interaction_log_proves_stdin_input():
    """Verify .harness_interactions proves the harness received stdin input for all 5 levels.

    The harness logs each level's input (regex_length, input_duration) only when
    input() returns. Five such entries prove stdin was used; manual file creation
    would require forging this structure.
    """
    lines = Path("/app/.harness_interactions").read_text().splitlines()
    # 1 start + 5 level interactions + 1 end = 7
    assert len(lines) >= 7, (
        "Interaction log must have 7+ lines (start, 5 levels, end) - "
        "proves harness received stdin for each level"
    )
    start_entry = json.loads(lines[0])
    assert "session_id" in start_entry and "start_time" in start_entry
    end_entry = json.loads(lines[-1])
    assert end_entry.get("status") == "completed"
    for i in range(1, 6):
        entry = json.loads(lines[i])
        assert entry.get("level") == i, f"Level {i} interaction missing or wrong level"
        assert "regex_length" in entry, f"Level {i} must log regex_length (stdin received)"
        assert "input_duration" in entry
