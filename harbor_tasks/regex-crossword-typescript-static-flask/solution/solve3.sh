#!/bin/bash
set -euo pipefail

# Create Python solver.
cat > /app/solver.py << 'PYEOF'
#!/usr/bin/env python3
"""Regex crossword solver for the provided 6x7 board."""
from __future__ import annotations

import json
import re
import sre_parse
import urllib.request
from collections.abc import Iterable

API = "http://127.0.0.1:5000"
ROWS = 6
COLS = 7
# Allowed character set from task instructions: letters and space.
CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ "


def _category_chars(category: int) -> list[str]:
    if category == sre_parse.CATEGORY_SPACE:
        return [" "]
    if category == sre_parse.CATEGORY_NOT_SPACE:
        return [ch for ch in CHARSET if ch != " "]
    if category == sre_parse.CATEGORY_DIGIT:
        return [ch for ch in CHARSET if ch.isdigit()]
    if category == sre_parse.CATEGORY_NOT_DIGIT:
        return [ch for ch in CHARSET if not ch.isdigit()]
    if category == sre_parse.CATEGORY_WORD:
        return [ch for ch in CHARSET if ch.isalnum() or ch == "_"]
    if category == sre_parse.CATEGORY_NOT_WORD:
        return [ch for ch in CHARSET if not (ch.isalnum() or ch == "_")]
    return []


def _chars_from_in_token(arg: list[tuple[int, object]]) -> list[str]:
    out: list[str] = []
    negate = False
    for op, value in arg:
        if op == sre_parse.NEGATE:
            negate = True
        elif op == sre_parse.LITERAL:
            out.append(chr(value))
        elif op == sre_parse.RANGE:
            lo, hi = value
            out.extend(chr(code) for code in range(lo, hi + 1))
        elif op == sre_parse.CATEGORY:
            out.extend(_category_chars(value))
    if negate:
        allowed = set(out)
        return [ch for ch in CHARSET if ch not in allowed]
    # Preserve order while deduplicating.
    return list(dict.fromkeys(ch for ch in out if ch in CHARSET))


def _expand_sequence(
    items: list[tuple[int, object]],
    idx: int,
    remaining: int,
    groups: dict[int, str],
) -> Iterable[tuple[str, dict[int, str]]]:
    if idx == len(items):
        if remaining == 0:
            yield "", groups
        return

    op, arg = items[idx]
    for frag, new_groups in _expand_single(op, arg, remaining, groups):
        frag_len = len(frag)
        if frag_len > remaining:
            continue
        for rest, rest_groups in _expand_sequence(
            items, idx + 1, remaining - frag_len, new_groups
        ):
            yield frag + rest, rest_groups


def _expand_repeated(
    sub_items: list[tuple[int, object]],
    count: int,
    remaining: int,
    groups: dict[int, str],
) -> Iterable[tuple[str, dict[int, str]]]:
    if count == 0:
        yield "", groups
        return

    for part_len in range(0, remaining + 1):
        for frag, g1 in _expand_sequence(sub_items, 0, part_len, groups):
            frag_len = len(frag)
            if frag_len > remaining:
                continue
            for rest, g2 in _expand_repeated(
                sub_items, count - 1, remaining - frag_len, g1
            ):
                yield frag + rest, g2


def _expand_single(
    op: int,
    arg: object,
    remaining: int,
    groups: dict[int, str],
) -> Iterable[tuple[str, dict[int, str]]]:
    if remaining < 0:
        return

    if op == sre_parse.LITERAL:
        ch = chr(arg)
        if ch in CHARSET:
            yield ch, groups
        return

    if op == sre_parse.IN:
        for ch in _chars_from_in_token(arg):
            yield ch, groups
        return

    if op == sre_parse.ANY:
        for ch in CHARSET:
            if ch != "\n":
                yield ch, groups
        return

    if op == sre_parse.CATEGORY:
        for ch in _category_chars(arg):
            yield ch, groups
        return

    if op == sre_parse.SUBPATTERN:
        group_num = arg[0]
        subpattern = arg[-1]
        sub_items = list(subpattern.data)
        for part_len in range(0, remaining + 1):
            for text, new_groups in _expand_sequence(sub_items, 0, part_len, groups):
                updated = dict(new_groups)
                if group_num:
                    updated[group_num] = text
                yield text, updated
        return

    if op == sre_parse.GROUPREF:
        ref = groups.get(arg)
        if ref is not None:
            yield ref, groups
        return

    if op == sre_parse.BRANCH:
        _none_value, branches = arg
        for branch in branches:
            branch_items = list(branch.data)
            for part_len in range(0, remaining + 1):
                yield from _expand_sequence(branch_items, 0, part_len, dict(groups))
        return

    if op == sre_parse.MAX_REPEAT:
        min_rep, max_rep, repeated = arg
        max_allowed = min(max_rep if max_rep != sre_parse.MAXREPEAT else remaining, remaining)
        sub_items = list(repeated.data)
        for rep_count in range(min_rep, max_allowed + 1):
            yield from _expand_repeated(sub_items, rep_count, remaining, dict(groups))
        return

    raise RuntimeError(f"Unsupported regex opcode for solver generation: {op}")


def generate_matching_strings(pattern: str, target_len: int) -> list[str]:
    parsed = sre_parse.parse(pattern)
    items = list(parsed.data)
    candidates = {
        s
        for s, _ in _expand_sequence(items, 0, target_len, {})
        if len(s) == target_len and re.fullmatch(pattern, s)
    }
    return sorted(candidates)


def fetch_board():
    with urllib.request.urlopen(f"{API}/api/board", timeout=5) as resp:
        return json.loads(resp.read().decode())


def solve(row_pats: list[str], col_pats: list[str]) -> list[str]:
    global CHARSET
    if len(row_pats) != ROWS or len(col_pats) != COLS:
        raise RuntimeError("Unexpected board dimensions")

    # Derive a tighter allowed alphabet from API patterns for faster solving.
    inferred_letters = sorted(
        {
            ch
            for pat in [*row_pats, *col_pats]
            for ch in pat
            if "A" <= ch <= "Z"
        }
    )
    CHARSET = ("".join(inferred_letters) + " ") if inferred_letters else CHARSET

    row_candidates = [generate_matching_strings(pat, COLS) for pat in row_pats]
    col_candidates = [generate_matching_strings(pat, ROWS) for pat in col_pats]

    for idx, options in enumerate(row_candidates):
        if not options:
            raise RuntimeError(f"Row pattern {idx} has no valid candidates")
    for idx, options in enumerate(col_candidates):
        if not options:
            raise RuntimeError(f"Column pattern {idx} has no valid candidates")

    # Prefix pruning against all valid column strings keeps the search tractable.
    col_prefix_sets: list[list[set[str]]] = []
    for candidates in col_candidates:
        prefix_levels = [set() for _ in range(ROWS + 1)]
        for cand in candidates:
            for prefix_len in range(ROWS + 1):
                prefix_levels[prefix_len].add(cand[:prefix_len])
        col_prefix_sets.append(prefix_levels)

    grid: list[str | None] = [None] * ROWS

    def backtrack(row_idx: int) -> bool:
        if row_idx == ROWS:
            return True
        for row in row_candidates[row_idx]:
            ok = True
            for col_idx in range(COLS):
                prefix = "".join(grid[r][col_idx] for r in range(row_idx) if grid[r] is not None)
                next_prefix = prefix + row[col_idx]
                if next_prefix not in col_prefix_sets[col_idx][row_idx + 1]:
                    ok = False
                    break
            if not ok:
                continue
            grid[row_idx] = row
            if backtrack(row_idx + 1):
                return True
            grid[row_idx] = None
        return False

    if not backtrack(0):
        raise RuntimeError("No valid solution found for provided patterns")
    return [row for row in grid if row is not None]


def main():
    data = fetch_board()
    grid = solve(data["row_patterns"], data["col_patterns"])
    print(json.dumps({"rows": grid}))


if __name__ == "__main__":
    main()
PYEOF
