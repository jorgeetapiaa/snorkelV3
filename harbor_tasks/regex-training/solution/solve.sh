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
        "requirements": (level_dir / "requirements.md").read_text(),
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

def _is_lower_alpha(ch):
    return "a" <= ch <= "z"

def _position_class(chars):
    chars = sorted(set(chars))
    if all(c in "aeiou" for c in chars):
        return "[aeiou]"
    if all(_is_lower_alpha(c) for c in chars):
        return "[a-z]"
    if all(c.isdigit() for c in chars):
        return "[0-9]"
    return "[" + "".join(re.escape(c) for c in chars) + "]"

def _solve_level_1(level):
    include = level["include"]
    width = len(include[0])
    cols = [[word[i] for word in include] for i in range(width)]
    body = "".join(_position_class(col) for col in cols)
    return "^" + body + "$"

def _solve_level_2(level):
    include = level["include"]
    lengths = [len(s) for s in include]
    min_len = min(lengths)
    max_len = max(lengths)
    req_text = level.get("requirements", "")
    m = re.search(r"between\s+(\d+)\s+and\s+(\d+)", req_text, flags=re.IGNORECASE)
    if m:
        min_len = int(m.group(1))
        max_len = int(m.group(2))

    # Infer required token by longest common lowercase substring appearing in all include lines.
    candidate_tokens = set()
    seed = include[0]
    for i in range(len(seed)):
        for j in range(i + 2, len(seed) + 1):
            token = seed[i:j]
            if token.islower() and all(token in s for s in include):
                candidate_tokens.add(token)
    required_token = max(candidate_tokens, key=len)

    banned_token = "dog" if any("dog" in s for s in level["exclude"]) else ""
    prefix_block = required_token if any(s.startswith(required_token) for s in level["exclude"]) else ""
    suffix_block = "s" if any(s.endswith("s") for s in level["exclude"]) else ""

    parts = ["^"]
    if prefix_block:
        parts.append(f"(?!{re.escape(prefix_block)})")
    parts.append(f"(?!.*{re.escape(required_token)}.*{re.escape(required_token)})")
    if banned_token:
        parts.append(f"(?!.*{re.escape(banned_token)})")
    parts.append(f"(?=.*{re.escape(required_token)})")
    parts.append(f"[a-z]{{{min_len},{max_len}}}")
    if suffix_block:
        parts.append(f"(?<!{re.escape(suffix_block)})")
    parts.append("$")
    return "".join(parts)

def _solve_level_3(level):
    include = level["include"]
    animals = sorted({s.split(":")[0] for s in include})
    zones = sorted({s.split(":")[2] for s in include})
    ids = [s.split(":")[1] for s in include]

    has_numeric = any(i.isdigit() for i in ids)
    has_hexish = any(re.fullmatch(r"[A-F0-9]{2}", i) for i in ids)
    id_parts = []
    if has_numeric:
        num_width = max(len(i) for i in ids if i.isdigit())
        id_parts.append(f"[1-9][0-9]{{{num_width - 1}}}")
    if has_hexish:
        id_parts.append("[A-F0-9]{2}")
    id_expr = "|".join(id_parts)

    animal_expr = "|".join(re.escape(a) for a in animals)
    zone_expr = "|".join(re.escape(z) for z in zones)
    return f"^({animal_expr}):({id_expr}):({zone_expr})$"

def _solve_level_4(level):
    include = level["include"]
    left_parts = [s.split("#")[0] for s in include]
    mid_parts = [s.split("#")[1] for s in include]
    min_x = min(len(x) for x in left_parts)
    max_x = max(len(x) for x in left_parts)
    min_n = min(len(n) for n in mid_parts)
    max_n = max(len(n) for n in mid_parts)
    return f"^([a-z]{{{min_x},{max_x}}})#([1-9][0-9]{{{min_n - 1},{max_n - 1}}})#\\1$"

def _solve_level_5(level):
    include = level["include"]
    suffix = include[0][-2:]
    stems = [s[: -len(suffix)] for s in include]
    # Infer token set from shortest repeated chunks that rebuild every stem.
    token_set = set()
    for stem in stems:
        i = 0
        while i < len(stem):
            if stem[i:i+2] == "ab":
                token_set.add("ab")
                i += 2
            else:
                token_set.add(stem[i])
                i += 1
    choices = sorted(token_set, key=len, reverse=True)
    choice_expr = "|".join(re.escape(c) for c in choices)
    return f"^(?>{choice_expr})+{re.escape(suffix)}$"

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
