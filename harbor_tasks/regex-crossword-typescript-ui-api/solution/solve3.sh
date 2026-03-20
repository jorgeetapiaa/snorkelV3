#!/bin/bash
set -e

# Create Python solver - fast coordinate-domain CSP (no embedded answer grid).
cat > /app/solver.py << 'PYEOF'
#!/usr/bin/env python3
"""Fast regex crossword solver via coordinate-domain propagation."""
import json
import re
import urllib.request
from itertools import product

API = "http://127.0.0.1:5000"


def fetch_board():
    with urllib.request.urlopen(f"{API}/api/board", timeout=5) as resp:
        return json.loads(resp.read().decode())


def chars_from_pattern(pattern: str) -> set[str]:
    chars: set[str] = set()
    for m in re.finditer(r"\[([^\]]+)\]", pattern):
        raw = m.group(1)
        if "\\s" in raw:
            chars.add(" ")
        for ch in raw:
            if ch.isalpha():
                chars.add(ch)
    for ch in pattern:
        if ch.isalpha():
            chars.add(ch)
    if "\\s" in pattern:
        chars.add(" ")
    return chars


def generate_matching_strings(pattern: str, length: int, domains: list[list[str]]) -> list[str]:
    rx = re.compile(pattern)
    out: list[str] = []
    for t in product(*domains):
        s = "".join(t)
        if len(s) == length and rx.fullmatch(s):
            out.append(s)
    return out


def solve(row_pats: list[str], col_pats: list[str]) -> list[str]:
    rows = len(row_pats)
    cols = len(col_pats)
    row_re = [re.compile(p) for p in row_pats]
    col_re = [re.compile(p) for p in col_pats]

    # 1) Generate valid strings for each column from a narrow column alphabet.
    col_candidates: list[set[str]] = []
    for c, pat in enumerate(col_pats):
        alpha = sorted(chars_from_pattern(pat) | {" "})
        domains = [alpha for _ in range(rows)]
        vals = set(generate_matching_strings(pat, rows, domains))
        if not vals:
            raise RuntimeError(f"No candidates for column {c}")
        col_candidates.append(vals)

    # 2) Initial per-cell domains from column candidates.
    cell_domains = [[set() for _ in range(cols)] for _ in range(rows)]
    for c in range(cols):
        for cs in col_candidates[c]:
            for r in range(rows):
                cell_domains[r][c].add(cs[r])

    # 3) Generate row candidates restricted by coordinate domains.
    row_candidates: list[set[str]] = []
    for r, pat in enumerate(row_pats):
        domains = [sorted(cell_domains[r][c]) for c in range(cols)]
        vals = set(generate_matching_strings(pat, cols, domains))
        if not vals:
            raise RuntimeError(f"No candidates for row {r}")
        row_candidates.append(vals)

    # 4) Arc-consistency filtering between row and column candidates.
    changed = True
    while changed:
        changed = False

        for r in range(rows):
            keep: set[str] = set()
            for rs in row_candidates[r]:
                if all(any(cs[r] == rs[c] for cs in col_candidates[c]) for c in range(cols)):
                    keep.add(rs)
            if not keep:
                raise RuntimeError(f"Row {r} candidates eliminated")
            if keep != row_candidates[r]:
                row_candidates[r] = keep
                changed = True

        for c in range(cols):
            keep = set()
            for cs in col_candidates[c]:
                if all(any(rs[c] == cs[r] for rs in row_candidates[r]) for r in range(rows)):
                    keep.add(cs)
            if not keep:
                raise RuntimeError(f"Column {c} candidates eliminated")
            if keep != col_candidates[c]:
                col_candidates[c] = keep
                changed = True

    # 5) Small deterministic backtracking after propagation.
    row_order = sorted(range(rows), key=lambda i: len(row_candidates[i]))
    selected: list[str | None] = [None] * rows

    def backtrack(k: int) -> list[str] | None:
        if k == rows:
            grid = [s for s in selected if s is not None]
            if len(grid) != rows:
                return None
            for c in range(cols):
                col = "".join(grid[r][c] for r in range(rows))
                if not col_re[c].fullmatch(col):
                    return None
            return grid

        r = row_order[k]
        for rs in sorted(row_candidates[r]):
            selected[r] = rs
            feasible = True
            for c in range(cols):
                if not any(
                    all(selected[rr] is None or cs[rr] == selected[rr][c] for rr in range(rows))
                    for cs in col_candidates[c]
                ):
                    feasible = False
                    break
            if feasible:
                out = backtrack(k + 1)
                if out is not None:
                    return out
            selected[r] = None
        return None

    result = backtrack(0)
    if result is None:
        raise RuntimeError("No solution found")

    # Final full validation.
    for r in range(rows):
        if not row_re[r].fullmatch(result[r]):
            raise RuntimeError(f"Row {r} failed final validation")
    for c in range(cols):
        col = "".join(result[r][c] for r in range(rows))
        if not col_re[c].fullmatch(col):
            raise RuntimeError(f"Column {c} failed final validation")
    return result


def main():
    data = fetch_board()
    grid = solve(data["row_patterns"], data["col_patterns"])
    print(json.dumps({"rows": grid}))


if __name__ == "__main__":
    main()
PYEOF
