#!/bin/bash
set -e

BOARD_FILE="/app/data/regex-crossword-board/board2.yaml"
CLI_PATH="/app/crossword_cli.py"

if [ ! -f "$BOARD_FILE" ]; then
    echo "Error: Board definition not found at $BOARD_FILE" >&2
    exit 1
fi

# Solve puzzle 2: pre-generate row candidates and column prefix sets for fast pruning
SOLVED=$(python3 << PYTHON_SOLVE
import re
import yaml
from itertools import product

def load_board(path):
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    return data["matrix"]["row_patterns"], data["matrix"]["col_patterns"]

def chars_from_patterns(patterns):
    s = set()
    for p in patterns:
        for m in re.finditer(r"\[([^\]]*)\]", p):
            for c in m.group(1).replace("\\\\", ""):
                if c.isalpha() and c not in "^-\\\\":
                    s.add(c)
        for c in p:
            if c.isalpha() and c not in "[](){}|*+?.^$\\\\":
                s.add(c)
    return "".join(sorted(s)) or "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def generate_row_candidates(pattern, chars, size=5):
    pat = re.compile(pattern)
    for t in product(chars, repeat=size):
        s = "".join(t)
        if pat.fullmatch(s):
            yield s

def build_column_prefix_sets(col_patterns, chars, size=5):
    """For each column, build set of valid prefixes of each length (for fast pruning)."""
    col_re = [re.compile(p) for p in col_patterns]
    prefix_sets = [[set() for _ in range(size + 1)] for _ in range(5)]
    for j in range(5):
        for t in product(chars, repeat=size):
            s = "".join(t)
            if col_re[j].fullmatch(s):
                for k in range(size + 1):
                    prefix_sets[j][k].add(s[:k])
    return prefix_sets

def columns_extendable(rows_so_far, prefix_sets):
    """Check if partial columns are prefixes of valid column strings (O(1) per column)."""
    n = len(rows_so_far)
    for j in range(5):
        partial = "".join(rows_so_far[i][j] for i in range(n))
        if partial not in prefix_sets[j][n]:
            return False
    return True

def solve(board_path):
    row_pats, col_pats = load_board(board_path)
    col_re = [re.compile(p) for p in col_pats]
    chars = chars_from_patterns(row_pats + col_pats)
    size = 5

    row_candidates = [list(generate_row_candidates(p, chars, size)) for p in row_pats]
    prefix_sets = build_column_prefix_sets(col_pats, chars, size)

    for r0 in row_candidates[0]:
        if not columns_extendable([r0], prefix_sets):
            continue
        for r1 in row_candidates[1]:
            if not columns_extendable([r0, r1], prefix_sets):
                continue
            for r2 in row_candidates[2]:
                if not columns_extendable([r0, r1, r2], prefix_sets):
                    continue
                for r3 in row_candidates[3]:
                    if not columns_extendable([r0, r1, r2, r3], prefix_sets):
                        continue
                    for r4 in row_candidates[4]:
                        rows = [r0, r1, r2, r3, r4]
                        if all(col_re[j].fullmatch("".join(rows[i][j] for i in range(size))) for j in range(size)):
                            return rows
    raise RuntimeError("No solution found")

grid = solve("$BOARD_FILE")
for row in grid:
    print(row)
PYTHON_SOLVE
)

echo "$SOLVED" > /app/solution2.txt

# Verify CLI accepts the solved grid with board2
echo "$SOLVED" | python3 "$CLI_PATH" "$BOARD_FILE" > /tmp/cli_out2.txt
if [ $? -ne 0 ]; then
    echo "Error: CLI rejected valid solution for puzzle 2" >&2
    exit 1
fi

echo "Puzzle 2 solution verified" >&2
