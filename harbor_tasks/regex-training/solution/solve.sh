#!/usr/bin/env bash
set -euo pipefail

cat << 'PYEOF' > /app/solve.py
#!/usr/bin/env python3
import re
import subprocess
import sys
from pathlib import Path

LEVEL_ROOT = Path("/app/levels")

def _read_lines(path):
    return [line.rstrip("\n") for line in path.read_text().splitlines() if line.strip()]

def _load_level(level):
    level_dir = LEVEL_ROOT / f"level-{level}"
    return {
        "level": level,
        "include": _read_lines(level_dir / "include.txt"),
        "exclude": _read_lines(level_dir / "exclude.txt"),
        "budget": int((level_dir / "budget.txt").read_text().strip()),
    }

def _test_regex(pattern, include, exclude):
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

def _solve_level_1(level):
    first_chars = "".join(sorted(set(s[0] for s in level["include"])))
    return f"^[{first_chars}]at$"

def _solve_level_2(level):
    return r"^(?!cat)(?=.*cat)[a-z]+(?<!s)$"

def _solve_level_3(level):
    animals = "|".join(sorted(set(s.split(":")[0] for s in level["include"] if ":" in s)))
    return f"^({animals}):([0-9]+)$"

def _solve_level_4(level):
    return r"^([a-z]{2,4})#\1$"

def _solve_level_5(level):
    return r"^(?>ab)+c$"

def _solve_level(level):
    solvers = {1: _solve_level_1, 2: _solve_level_2, 3: _solve_level_3, 4: _solve_level_4, 5: _solve_level_5}
    return solvers[level["level"]](level)

def main():
    solutions = []
    for i in range(1, 6):
        level = _load_level(i)
        solution = _solve_level(level)
        if not _test_regex(solution, level["include"], level["exclude"]):
            print(f"Level {i}: solution failed validation", file=sys.stderr)
            return 1
        if len(solution) > level["budget"]:
            print(f"Level {i}: exceeds budget", file=sys.stderr)
            return 1
        solutions.append(solution)
    proc = subprocess.Popen(
        ["python3", "/app/harness.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    stdout, _ = proc.communicate(input="\n".join(solutions) + "\n", timeout=60)
    print(stdout, end="")
    return proc.returncode if proc.returncode is not None else 1

if __name__ == "__main__":
    sys.exit(main())
PYEOF

python3 /app/solve.py
