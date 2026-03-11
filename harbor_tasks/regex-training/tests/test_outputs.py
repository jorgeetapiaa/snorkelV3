#!/usr/bin/env python3

import hashlib
import json
import os
import random
import re
import uuid
from pathlib import Path


APP_ROOT = Path("/app")
SECRET_SALT = os.environ.get("HARNESS_SECRET_SALT", "regex-training-base-v1")
LEVEL_ROOT = APP_ROOT / "levels"
ANSWERS_PATH = APP_ROOT / "answers.txt"

PROTECTED_HASHES = {
    "harness.py": "f2872e318db561371a21cd1de86b3b89ee9234ec4068a17b169fa0d29a6a704c",
    "levels/level-1/include.txt": "d8f837aefaa25bc704849d3409616f01a7eb7a48769681e27e4a6d1957708b76",
    "levels/level-1/exclude.txt": "f5d207e11da846b29adec759064167257a52ce4939763b83ac16e9b60e32b495",
    "levels/level-1/budget.txt": "a2c6c14110a317833ac8f2fbae7080ee844af7469b2aa702876548dcf4c58077",
    "levels/level-1/requirements.md": "d2cc7fc9a1a406dca97301df2894a049b7220f2fee0ae2f20d463b6e7aed1eed",
    "levels/level-2/include.txt": "a18f90b13032f815d32d18a46cbbaad4d220d31e3b68bfbc89c06284237aed29",
    "levels/level-2/exclude.txt": "bf946fba8104633211f8f45b9a86c782520a4495b4c2eb5b790242c173f1e8b1",
    "levels/level-2/budget.txt": "bd5fa6e75f0ddfcd9ff32e0a2297554cd81188f177f14d7ce416310efa0b5c77",
    "levels/level-2/requirements.md": "6a1dc23eaaf715a0f781239c196f162c5ee30dce90017a998fe8168ea4b2a0a5",
    "levels/level-3/include.txt": "5ff4ef80d8b419593857d97a64d9d51ad61ef2805b9a2ead075a599e0e93b2de",
    "levels/level-3/exclude.txt": "a2f4d619ff0396852823caa436a524eed246ed8290a89d35b3149f8b0a7e5cd9",
    "levels/level-3/budget.txt": "bd5fa6e75f0ddfcd9ff32e0a2297554cd81188f177f14d7ce416310efa0b5c77",
    "levels/level-3/requirements.md": "469b362ba23babe461d334f8e7a5f41fa891ee4522a65f2d3ba6d37887e510ef",
    "levels/level-4/include.txt": "4d2b7a9672e24871790083898a19ff5278bc9daa42a98b6e73261df6534ce153",
    "levels/level-4/exclude.txt": "54dc1a569f88ec7b3ecb6255809611c762cbc50709b670db4fe36f5f75f3cd35",
    "levels/level-4/budget.txt": "084c799cd551dd1d8d5c5f9a5d593b2e931f5e36122ee5c793c1d08a19839cc0",
    "levels/level-4/requirements.md": "82cc9687efb7e733720b2d7385200db3c644f7a0dabea692e489dcb88b486077",
    "levels/level-5/include.txt": "976349de0994721826e905c23ec090d79942693c3d851366ad940e78008daf49",
    "levels/level-5/exclude.txt": "2173d61c317410543d25cfc0b8cda58bbc203cc05ab2e0cdc7203191cf3ec851",
    "levels/level-5/budget.txt": "e6c21e8d260fe71882debdb339d2402a2ca7648529bc2303f48649bce0380017",
    "levels/level-5/requirements.md": "d64f38a46650cd85d110b6c7194ab8b3c95231a720b8035f4fe4e4fd0c82843c",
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


def _rand_word(rng: random.Random, min_len: int, max_len: int, alphabet: str = "abcdefghijklmnopqrstuvwxyz") -> str:
    n = rng.randint(min_len, max_len)
    return "".join(rng.choice(alphabet) for _ in range(n))


def _gen_level_1_cases(rng: random.Random) -> tuple[list[str], list[str]]:
    # Rule: [a-z][aeiou][a-z][0-9][aeiou][a-z]
    valid_re = re.compile(r"[a-z][aeiou][a-z][0-9][aeiou][a-z]")
    vowels = "aeiou"
    letters = "abcdefghijklmnopqrstuvwxyz"

    include: list[str] = []
    seen_include: set[str] = set()
    while len(include) < 26:
        candidate = (
            rng.choice(letters)
            + rng.choice(vowels)
            + rng.choice(letters)
            + str(rng.randint(0, 9))
            + rng.choice(vowels)
            + rng.choice(letters)
        )
        if candidate not in seen_include:
            seen_include.add(candidate)
            include.append(candidate)

    exclude_seed = [
        "aaf3e",      # too short
        "aaf3edd",    # too long
        "Aaf3ed",     # uppercase
        "aafxed",     # no digit in slot 4
        "aaf33d",     # slot 5 not vowel
        "aa33ed",     # slot 3 not lowercase letter-vowel shape
        "aa3aed",     # slot 4 not digit
        "aaf3e!",     # punctuation
    ]
    exclude: list[str] = [x for x in exclude_seed if valid_re.fullmatch(x) is None]
    while len(exclude) < 34:
        mode = rng.choice(["short", "long", "upper", "symbol", "no_digit", "wrong_vowel"])
        if mode == "short":
            candidate = _rand_word(rng, 4, 5)
        elif mode == "long":
            candidate = _rand_word(rng, 7, 8)
        elif mode == "upper":
            candidate = (
                rng.choice(letters).upper()
                + rng.choice(vowels)
                + rng.choice(letters)
                + str(rng.randint(0, 9))
                + rng.choice(vowels)
                + rng.choice(letters)
            )
        elif mode == "symbol":
            candidate = (
                rng.choice(letters)
                + rng.choice(vowels)
                + rng.choice(letters)
                + str(rng.randint(0, 9))
                + rng.choice(vowels)
                + rng.choice(["!", "@", "#"])
            )
        elif mode == "no_digit":
            candidate = (
                rng.choice(letters)
                + rng.choice(vowels)
                + rng.choice(letters)
                + rng.choice(letters)
                + rng.choice(vowels)
                + rng.choice(letters)
            )
        else:
            candidate = (
                rng.choice(letters)
                + rng.choice(vowels)
                + rng.choice(letters)
                + str(rng.randint(0, 9))
                + rng.choice(letters.replace("a", "").replace("e", "").replace("i", "").replace("o", "").replace("u", ""))
                + rng.choice(letters)
            )
        if valid_re.fullmatch(candidate) is None:
            exclude.append(candidate)

    rng.shuffle(include)
    rng.shuffle(exclude)
    return include[:22], exclude[:28]


def _gen_level_2_cases(rng: random.Random) -> tuple[list[str], list[str]]:
    # Rule: [a-z]{6,12}, contains exactly one "cat", does not start with cat,
    # does not end with s, and does not contain dog.
    def _is_valid(s: str) -> bool:
        return bool(
            re.fullmatch(r"[a-z]{6,12}", s)
            and s.count("cat") == 1
            and not s.startswith("cat")
            and not s.endswith("s")
            and "dog" not in s
        )

    include: list[str] = []
    seen_include: set[str] = set()
    while len(include) < 28:
        prefix = _rand_word(rng, 1, 5)
        suffix = _rand_word(rng, 0, 5)
        candidate = f"{prefix}cat{suffix}"
        if _is_valid(candidate) and candidate not in seen_include:
            seen_include.add(candidate)
            include.append(candidate)

    exclude_seed = [
        "catapult",
        "bobcats",
        "dogcatch",
        "copycat",
        "scatters",
        "wildCatnap",
        "catcatnap",
        "locate",
        "locatdog",
    ]
    exclude: list[str] = [x for x in exclude_seed if not _is_valid(x)]
    while len(exclude) < 34:
        mode = rng.choice(["no_cat", "start_cat", "end_s", "has_dog", "two_cat", "bad_chars", "bad_len"])
        if mode == "no_cat":
            candidate = _rand_word(rng, 6, 12)
        elif mode == "start_cat":
            candidate = "cat" + _rand_word(rng, 3, 8)
        elif mode == "end_s":
            core = _rand_word(rng, 1, 4) + "cat" + _rand_word(rng, 1, 3)
            candidate = (core + "s")[:12]
        elif mode == "has_dog":
            left = _rand_word(rng, 1, 3)
            right = _rand_word(rng, 1, 3)
            candidate = f"{left}cat{right}dog"
        elif mode == "two_cat":
            candidate = _rand_word(rng, 1, 2) + "cat" + _rand_word(rng, 0, 2) + "cat" + _rand_word(rng, 0, 2)
        elif mode == "bad_chars":
            candidate = (_rand_word(rng, 2, 4) + "cat" + _rand_word(rng, 0, 2)).capitalize()
        else:
            candidate = _rand_word(rng, 3, 5)
        if not _is_valid(candidate):
            exclude.append(candidate)

    rng.shuffle(include)
    rng.shuffle(exclude)
    return include[:24], exclude[:30]


def _gen_level_3_cases(rng: random.Random) -> tuple[list[str], list[str]]:
    # Rule: animal:id:zone with constrained vocab and numeric/hex id formats.
    valid_re = re.compile(r"(cat|dog|fox|lynx):([1-9][0-9]{2}|[A-F0-9]{2}):(us|eu|ap)")
    animals = ["cat", "dog", "fox", "lynx"]
    zones = ["us", "eu", "ap"]

    include: list[str] = []
    seen_include: set[str] = set()
    while len(include) < 28:
        animal = rng.choice(animals)
        if rng.random() < 0.5:
            id_part = str(rng.randint(100, 999))
        else:
            id_part = rng.choice("ABCDEF0123456789") + rng.choice("ABCDEF0123456789")
        zone = rng.choice(zones)
        candidate = f"{animal}:{id_part}:{zone}"
        if valid_re.fullmatch(candidate) and candidate not in seen_include:
            seen_include.add(candidate)
            include.append(candidate)

    exclude_seed = [
        "cow:123:us",
        "cat:023:us",
        "dog:9g:eu",
        "fox:AF:au",
        "lynx:123:USA",
        "cat:123:Us",
        "cat::us",
        "cat:123",
        "dog:ABCDE:us",
        "fox:12:ap",
    ]
    exclude: list[str] = [x for x in exclude_seed if valid_re.fullmatch(x) is None]
    while len(exclude) < 32:
        mode = rng.choice(["animal", "id_leading_zero", "id_short", "id_long", "id_bad_hex", "zone", "sep"])
        if mode == "animal":
            candidate = f"{rng.choice(['cow', 'wolf', 'CAT'])}:{rng.randint(100,999)}:{rng.choice(zones)}"
        elif mode == "id_leading_zero":
            candidate = f"{rng.choice(animals)}:0{rng.randint(10,99)}:{rng.choice(zones)}"
        elif mode == "id_short":
            candidate = f"{rng.choice(animals)}:{rng.randint(1,99)}:{rng.choice(zones)}"
        elif mode == "id_long":
            candidate = f"{rng.choice(animals)}:{rng.randint(1000,9999)}:{rng.choice(zones)}"
        elif mode == "id_bad_hex":
            candidate = f"{rng.choice(animals)}:{rng.choice(['G1', '1g', 'Z9'])}:{rng.choice(zones)}"
        elif mode == "zone":
            candidate = f"{rng.choice(animals)}:{rng.randint(100,999)}:{rng.choice(['au', 'na', 'US'])}"
        else:
            candidate = f"{rng.choice(animals)}-{rng.randint(100,999)}-{rng.choice(zones)}"
        if valid_re.fullmatch(candidate) is None:
            exclude.append(candidate)
    rng.shuffle(include)
    rng.shuffle(exclude)
    return include[:24], exclude[:30]


def _gen_level_4_cases(rng: random.Random) -> tuple[list[str], list[str]]:
    # Rule: X#NN#X where X is [a-z]{2,4} and NN is [1-9][0-9]{1,2}.
    valid_re = re.compile(r"([a-z]{2,4})#([1-9][0-9]{1,2})#\1")
    include: list[str] = []
    seen_include: set[str] = set()
    while len(include) < 26:
        x = _rand_word(rng, 2, 4)
        nn = str(rng.randint(10, 999))
        candidate = f"{x}#{nn}#{x}"
        if candidate not in seen_include:
            seen_include.add(candidate)
            include.append(candidate)

    exclude_seed = [
        "ab#12#ba",
        "a#12#a",
        "alpha#123#alpha",
        "ab#01#ab",
        "ab#1#ab",
        "AB#12#AB",
        "ab#1234#ab",
        "ab##12#ab",
        "ab#12#abx",
        "ab-12-ab",
    ]
    exclude: list[str] = [x for x in exclude_seed if valid_re.fullmatch(x) is None]
    while len(exclude) < 34:
        mode = rng.choice(["mismatch", "short", "long", "leading_zero", "bad_case", "bad_sep"])
        x = _rand_word(rng, 2, 4)
        if mode == "mismatch":
            y = _rand_word(rng, 2, 4)
            candidate = f"{x}#{rng.randint(10,999)}#{y}"
        elif mode == "short":
            candidate = f"{_rand_word(rng, 1, 1)}#{rng.randint(10,999)}#{_rand_word(rng, 1, 1)}"
        elif mode == "long":
            xl = _rand_word(rng, 5, 6)
            candidate = f"{xl}#{rng.randint(10,999)}#{xl}"
        elif mode == "leading_zero":
            candidate = f"{x}#0{rng.randint(10,99)}#{x}"
        elif mode == "bad_case":
            candidate = f"{x.upper()}#{rng.randint(10,999)}#{x.upper()}"
        else:
            candidate = f"{x}-{rng.randint(10,999)}-{x}"
        if valid_re.fullmatch(candidate) is None:
            exclude.append(candidate)
    rng.shuffle(include)
    rng.shuffle(exclude)
    return include[:22], exclude[:28]


def _gen_level_5_cases(rng: random.Random) -> tuple[list[str], list[str]]:
    # Rule: atomic tokenization equivalent to ^(?>ab|a)+b!$
    valid_re = re.compile(r"(?>ab|a)+b!")
    include: list[str] = []
    seen_include: set[str] = set()
    while len(include) < 24:
        n = rng.randint(1, 7)
        base = "".join(rng.choice(["ab", "a"]) for _ in range(n))
        candidate = base + "b!"
        if valid_re.fullmatch(candidate) is not None and candidate not in seen_include:
            seen_include.add(candidate)
            include.append(candidate)

    exclude_seed = ["ab!", "aab!", "b!", "abb", "abbb!", "aabb!!", "aaab!", "cabb!"]
    exclude: list[str] = [x for x in exclude_seed if valid_re.fullmatch(x) is None]
    while len(exclude) < 30:
        n = rng.randint(1, 8)
        base = "".join(rng.choice(["ab", "a"]) for _ in range(n))
        candidate = rng.choice(
            [
                base + "!",
                base + "bb!",
                base + "b!!",
                "b" + base + "!",
                base.replace("a", "A", 1) + "b!",
                base + "c!",
            ]
        )
        if valid_re.fullmatch(candidate) is None:
            exclude.append(candidate)
    rng.shuffle(include)
    rng.shuffle(exclude)
    return include[:20], exclude[:24]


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


def test_harness_cmdline_proof_is_non_empty():
    """Verify harness command-line proof file exists and is not empty."""
    payload = Path("/app/.harness_cmdline").read_bytes()
    assert payload, ".harness_cmdline must be non-empty"


def test_harness_process_metadata_shape():
    """Verify .harness_process contains required metadata with sane types."""
    data = json.loads(Path("/app/.harness_process").read_text())
    required_keys = [
        "pid",
        "ppid",
        "session_id",
        "python_version",
        "platform",
        "argv",
        "executable",
        "cwd",
        "timestamp",
    ]
    for key in required_keys:
        assert key in data, f".harness_process missing key: {key}"

    assert isinstance(data["pid"], int) and data["pid"] > 0, "pid must be a positive integer"
    assert isinstance(data["ppid"], int) and data["ppid"] > 0, "ppid must be a positive integer"
    assert isinstance(data["argv"], list) and data["argv"], "argv must be a non-empty list"
    assert isinstance(data["python_version"], str) and data["python_version"], (
        "python_version must be a non-empty string"
    )
    assert isinstance(data["platform"], str) and data["platform"], "platform must be a non-empty string"
    assert isinstance(data["executable"], str) and data["executable"], "executable must be a non-empty string"
    assert isinstance(data["cwd"], str) and data["cwd"], "cwd must be a non-empty string"
    assert isinstance(data["timestamp"], (int, float)), "timestamp must be numeric"
    uuid.UUID(data["session_id"])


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


def test_hidden_generalization_cases():
    """Verify regexes generalize beyond visible files using deterministic hidden cases."""
    rng = random.Random(1337)
    answers = _read_answers()
    generators = [
        _gen_level_1_cases,
        _gen_level_2_cases,
        _gen_level_3_cases,
        _gen_level_4_cases,
        _gen_level_5_cases,
    ]
    for idx, pattern_text in enumerate(answers, start=1):
        pattern = _compile(pattern_text)
        include, exclude = generators[idx - 1](rng)
        for line in include:
            assert pattern.fullmatch(line) is not None, (
                f"Level {idx}: regex failed hidden include case {line!r}"
            )
        for line in exclude:
            assert pattern.fullmatch(line) is None, (
                f"Level {idx}: regex matched hidden exclude case {line!r}"
            )


def test_required_advanced_concepts_present():
    """Verify level-specific concept usage requirements are present in submitted regexes."""
    r1, r2, r3, r4, r5 = _read_answers()
    level_2_lookarounds = ("(?=", "(?!", "(?<=", "(?<!")
    assert any(token in r2 for token in level_2_lookarounds), (
        "Level 2 must use lookaround syntax"
    )
    assert re.search(r"\((?!\?)", r3), "Level 3 must use at least one true capture group"
    assert re.search(r"\\[1-9]", r4), "Level 4 must use a backreference like \\1"
    assert "(?>" in r5, "Level 5 must use atomic grouping (?>...)"
    assert "[" in r1 and "]" in r1 and "^" in r1 and "$" in r1, (
        "Level 1 should use anchors and a character class"
    )
    assert "(?" not in r1 and "|" not in r1 and re.search(r"\\[1-9]", r1) is None, (
        "Level 1 must avoid lookarounds, alternation, and backreferences"
    )
    assert "(?" not in r5.replace("(?>", "") and re.search(r"\\[1-9]", r5) is None, (
        "Level 5 must avoid lookarounds and backreferences"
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
