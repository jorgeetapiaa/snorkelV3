#!/bin/bash
set -e

BOARD_FILE="/app/data/regex-crossword-board/board.yaml"
CLI_PATH="/app/crossword_cli.py"

if [ ! -f "$BOARD_FILE" ]; then
    echo "Error: Board definition not found at $BOARD_FILE" >&2
    exit 1
fi

# Solve programmatically from board.yaml - derive answer via constraint satisfaction (no hardcoding)
SOLVED=$(python3 << PYTHON_SOLVE
import re
import yaml
from pathlib import Path
from itertools import product

def load_board(path):
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    return data["matrix"]["row_patterns"], data["matrix"]["col_patterns"]

def chars_from_patterns(patterns):
    """Extract candidate chars from regex character classes in patterns."""
    s = set()
    for p in patterns:
        for m in re.finditer(r"\[([^\]]*)\]", p):
            for c in m.group(1).replace("\\\\", ""):
                if c not in "^-\\\\":
                    s.add(c)
        for c in p:
            if c not in "[](){}|*+?.^$\\\\":
                s.add(c)
    return "".join(sorted(s)) or "?!"

def solve(board_path):
    row_pats, col_pats = load_board(board_path)
    row_re = [re.compile(p) for p in row_pats]
    col_re = [re.compile(p) for p in col_pats]
    full_chars = chars_from_patterns(row_pats + col_pats)
    size = 5
    for chars in ["?!", full_chars]:
        for r0 in product(chars, repeat=size):
            r0s = "".join(r0)
            if not row_re[0].fullmatch(r0s):
                continue
            for r1 in product(chars, repeat=size):
                r1s = "".join(r1)
                if not row_re[1].fullmatch(r1s):
                    continue
                for r2 in product(chars, repeat=size):
                    r2s = "".join(r2)
                    if not row_re[2].fullmatch(r2s):
                        continue
                    for r3 in product(chars, repeat=size):
                        r3s = "".join(r3)
                        if not row_re[3].fullmatch(r3s):
                            continue
                        for r4 in product(chars, repeat=size):
                            r4s = "".join(r4)
                            if not row_re[4].fullmatch(r4s):
                                continue
                            rows = [r0s, r1s, r2s, r3s, r4s]
                            if all(col_re[j].fullmatch("".join(rows[i][j] for i in range(size))) for j in range(size)):
                                return rows
    raise RuntimeError("No solution found")

grid = solve("$BOARD_FILE")
for row in grid:
    print(row)
PYTHON_SOLVE
)

echo "$SOLVED" > /app/solution.txt

# Verify CLI accepts the solved grid
echo "$SOLVED" | python3 "$CLI_PATH" "$BOARD_FILE" > /tmp/cli_out.txt
if [ $? -ne 0 ]; then
    echo "Error: CLI rejected valid solution for puzzle 1" >&2
    exit 1
fi

echo "Puzzle 1 solution verified" >&2
