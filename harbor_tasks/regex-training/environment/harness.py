#!/usr/bin/env python3

import hashlib
import json
import os
import platform
import re
import sys
import time
import uuid
from pathlib import Path


LEVEL_ROOT = Path("/app/levels")
SESSION_ID = str(uuid.uuid4())
# Allows stronger verifier-side secret injection when available.
SECRET_SALT = os.environ.get("HARNESS_SECRET_SALT", "regex-training-base-v1")


def _read_lines(path: Path) -> list[str]:
    return [line.rstrip("\n") for line in path.read_text().splitlines() if line.strip()]


def _load_level(level: int) -> dict[str, object]:
    level_dir = LEVEL_ROOT / f"level-{level}"
    include = _read_lines(level_dir / "include.txt")
    exclude = _read_lines(level_dir / "exclude.txt")
    budget = int((level_dir / "budget.txt").read_text().strip())
    requirement = (level_dir / "requirements.md").read_text().strip()
    return {
        "level": level,
        "include": include,
        "exclude": exclude,
        "budget": budget,
        "requirement": requirement,
    }


def _write_process_fingerprint() -> None:
    payload = {
        "pid": os.getpid(),
        "ppid": os.getppid(),
        "session_id": SESSION_ID,
        "python_version": sys.version,
        "platform": platform.platform(),
        "argv": sys.argv,
        "executable": sys.executable,
        "cwd": os.getcwd(),
        "timestamp": time.time(),
    }
    Path("/app/.harness_process").write_text(json.dumps(payload))


def _write_cmdline_proof() -> None:
    proc_cmdline = Path(f"/proc/{os.getpid()}/cmdline")
    output = Path("/app/.harness_cmdline")
    if proc_cmdline.exists():
        output.write_bytes(proc_cmdline.read_bytes())
    else:
        output.write_text(" ".join(sys.argv))


def _check_regex(pattern: str, include: list[str], exclude: list[str]) -> tuple[bool, str]:
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        return False, f"Invalid regex: {exc}"

    for line in include:
        if compiled.fullmatch(line) is None:
            return False, f"Did not match include line: {line!r}"
    for line in exclude:
        if compiled.fullmatch(line) is not None:
            return False, f"Incorrectly matched exclude line: {line!r}"
    return True, "ok"


def _run_level(level_data: dict[str, object]) -> tuple[bool, str]:
    level = level_data["level"]
    include = level_data["include"]
    exclude = level_data["exclude"]
    budget = level_data["budget"]
    requirement = level_data["requirement"]

    print(f"\n=== Level {level} of 5 ===")
    print(f"Budget: {budget}")
    print("\nRequirement:")
    print(requirement)
    print("\nInclude lines:")
    for item in include:
        print(f'  + "{item}"')
    print("\nExclude lines:")
    for item in exclude:
        print(f'  - "{item}"')
    print("\nEnter regex: ", end="", flush=True)

    input_start = time.time()
    submitted = input().strip()
    input_end = time.time()

    interaction = {
        "level": level,
        "display_time": input_start,
        "input_start": input_start,
        "input_end": input_end,
        "input_duration": input_end - input_start,
        "regex_length": len(submitted),
    }
    with Path("/app/.harness_interactions").open("a") as f:
        f.write(json.dumps(interaction) + "\n")

    if len(submitted) > budget:
        print(f"FAIL: Budget exceeded ({len(submitted)} > {budget})")
        return False, submitted

    ok, reason = _check_regex(submitted, include, exclude)
    if not ok:
        print(f"FAIL: {reason}")
        return False, submitted

    print("PASS")
    return True, submitted


def _verification_signature(rows: list[dict[str, object]]) -> str:
    chunk = json.dumps(rows, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{chunk}|{SESSION_ID}|{SECRET_SALT}".encode()).hexdigest()


def main() -> int:
    print("Regex Training Game")
    print("Solve all 5 levels.")

    _write_process_fingerprint()
    _write_cmdline_proof()

    Path("/app/.harness_started").write_text(
        f"harness_started|{SESSION_ID}\n"
        f"pid:{os.getpid()}\n"
        f"timestamp:{time.time()}\n"
    )
    Path("/app/.harness_interactions").write_text(
        json.dumps({"session_id": SESSION_ID, "start_time": time.time()}) + "\n"
    )

    levels = [_load_level(i) for i in range(1, 6)]
    submitted_regexes: list[str] = []
    verification_rows: list[dict[str, object]] = []

    for level in levels:
        passed, submitted = _run_level(level)
        if not passed:
            Path("/app/.harness_failed").write_text(
                f"failed|level={level['level']}|session={SESSION_ID}\n"
            )
            return 1
        submitted_regexes.append(submitted)
        include = level["include"]
        exclude = level["exclude"]
        verification_rows.append(
            {
                "level": level["level"],
                "regex": submitted,
                "budget": level["budget"],
                "includes_hash": hashlib.sha256("|".join(sorted(include)).encode()).hexdigest()[:8],
                "excludes_hash": hashlib.sha256("|".join(sorted(exclude)).encode()).hexdigest()[:8],
                "test_count": len(include) + len(exclude),
            }
        )

    with Path("/app/.harness_interactions").open("a") as f:
        f.write(json.dumps({"session_id": SESSION_ID, "end_time": time.time(), "status": "completed"}) + "\n")

    signature = _verification_signature(verification_rows)
    with Path("/app/.harness_completed").open("w") as f:
        f.write(f"all_rounds_passed|{signature}\n")
        f.write(f"session_id|{SESSION_ID}\n")
        f.write(f"process_id|{os.getpid()}\n")
        f.write(f"completion_time|{time.time()}\n")
        f.write(json.dumps(verification_rows))

    # Keep completion marker timestamp <= answers timestamp for order verification.
    time.sleep(0.05)
    Path("/app/answers.txt").write_text("\n".join(submitted_regexes) + "\n")
    print("\nCompleted all levels. Solutions written to /app/answers.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
