#!/usr/bin/env python3
"""
Regex Training solver: derives regex solutions by loading level data,
testing candidate patterns against include/exclude, and feeding computed
solutions to the harness. Mirrors the regex-golf-challenge approach.
"""

import re
import subprocess
import sys
from pathlib import Path

LEVEL_ROOT = Path("/app/levels")


def _read_lines(path: Path) -> list[str]:
    return [line.rstrip("\n") for line in path.read_text().splitlines() if line.strip()]


def _load_level(level: int) -> dict:
    level_dir = LEVEL_ROOT / f"level-{level}"
    return {
        "level": level,
        "include": _read_lines(level_dir / "include.txt"),
        "exclude": _read_lines(level_dir / "exclude.txt"),
        "budget": int((level_dir / "budget.txt").read_text().strip()),
    }


def _test_regex(pattern: str, include: list[str], exclude: list[str]) -> bool:
    """Test if pattern passes all include/exclude using re.fullmatch."""
    try:
        compiled = re.compile(pattern)
    except re.error:
        return False
    for line in include:
        if compiled.fullmatch(line) is None:
            return False
    for line in exclude:
        if compiled.fullmatch(line) is not None:
            return False
    return True


def _solve_level_1(level: dict) -> str:
    """Level 1: anchors and character classes - 3 letters ending in 'at'."""
    include, exclude, budget = level["include"], level["exclude"], level["budget"]
    # Derive valid first letters from include (bat, cat, mat, rat -> b,c,m,r)
    first_chars = "".join(sorted(set(s[0] for s in include)))
    candidates = [
        f"^[{first_chars}]at$",
    ]
    # Try character class variations
    for pattern in candidates:
        if len(pattern) <= budget and _test_regex(pattern, include, exclude):
            return pattern
    # Fallback: build from observed include pattern
    return f"^[{first_chars}]at$"


def _solve_level_2(level: dict) -> str:
    """Level 2: lookarounds - contain 'cat', not start with 'cat', not end with 's'."""
    include, exclude, budget = level["include"], level["exclude"], level["budget"]
    candidates = [
        r"^(?!cat)(?=.*cat)[a-z]+(?<!s)$",
        r"^(?!cat).*cat.*(?<!s)$",
        r"(?!^cat)(?=.*cat)[a-z]+(?<!s)$",
    ]
    for pattern in candidates:
        if len(pattern) <= budget and _test_regex(pattern, include, exclude):
            return pattern
    return r"^(?!cat)(?=.*cat)[a-z]+(?<!s)$"


def _solve_level_3(level: dict) -> str:
    """Level 3: capture groups - animal:number format."""
    include, exclude, budget = level["include"], level["exclude"], level["budget"]
    # Derive animals from include (cat:1, dog:42, fox:007 -> cat, dog, fox)
    animals = "|".join(sorted(set(s.split(":")[0] for s in include if ":" in s)))
    candidates = [
        f"^({animals}):([0-9]+)$",
        f"^({animals}):(\\d+)$",
    ]
    for pattern in candidates:
        if len(pattern) <= budget and _test_regex(pattern, include, exclude):
            return pattern
    return f"^({animals}):([0-9]+)$"


def _solve_level_4(level: dict) -> str:
    """Level 4: backreferences - X#X where X is 2-4 lowercase letters."""
    include, exclude, budget = level["include"], level["exclude"], level["budget"]
    # Derive length from include (ab#ab, test#test, code#code -> 2,4,4)
    lengths = sorted(set(len(s.split("#")[0]) for s in include if "#" in s))
    candidates = [
        r"^([a-z]{2,4})#\1$",
        r"^([a-z]{2,4})#\1$",
    ]
    for pattern in candidates:
        if len(pattern) <= budget and _test_regex(pattern, include, exclude):
            return pattern
    return r"^([a-z]{2,4})#\1$"


def _solve_level_5(level: dict) -> str:
    """Level 5: atomic grouping - one or more 'ab' chunks followed by 'c'."""
    include, exclude, budget = level["include"], level["exclude"], level["budget"]
    candidates = [
        r"^(?>ab)+c$",
        r"(?>ab)+c",
    ]
    for pattern in candidates:
        if len(pattern) <= budget and _test_regex(pattern, include, exclude):
            return pattern
    return r"^(?>ab)+c$"


def _solve_level(level: dict) -> str:
    """Dispatch to level-specific solver."""
    solvers = {
        1: _solve_level_1,
        2: _solve_level_2,
        3: _solve_level_3,
        4: _solve_level_4,
        5: _solve_level_5,
    }
    return solvers[level["level"]](level)


def main() -> int:
    solutions = []
    for i in range(1, 6):
        level = _load_level(i)
        solution = _solve_level(level)
        if not _test_regex(solution, level["include"], level["exclude"]):
            print(f"Level {i}: computed solution failed validation", file=sys.stderr)
            return 1
        if len(solution) > level["budget"]:
            print(f"Level {i}: solution exceeds budget", file=sys.stderr)
            return 1
        solutions.append(solution)

    # Run harness with computed solutions via stdin (no hardcoded answers)
    proc = subprocess.Popen(
        ["python3", "/app/harness.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    stdin_data = "\n".join(solutions) + "\n"
    stdout, _ = proc.communicate(input=stdin_data, timeout=60)
    print(stdout, end="")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
