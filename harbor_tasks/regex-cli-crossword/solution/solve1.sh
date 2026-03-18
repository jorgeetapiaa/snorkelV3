#!/bin/bash
set -e

# Create crossword_cli.py - loads board from YAML, validates with re.fullmatch (no hardcoded answer)
# CLI accepts optional board path as first argument; defaults to board.yaml
python3 << 'PYTHON_CLI'
cli_source = r'''#!/usr/bin/env python3
"""Interactive 5x5 regex crossword CLI - loads patterns from board YAML, validates with re.fullmatch()."""

import re
import sys
import yaml
from pathlib import Path

DEFAULT_BOARD = Path("/app/data/regex-crossword-board/board.yaml")

def get_board_path():
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    return DEFAULT_BOARD

def load_board(path):
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    matrix = data["matrix"]
    return matrix["row_patterns"], matrix["col_patterns"]

def validate_rows(rows, row_patterns):
    errors = []
    for i, (row, pat) in enumerate(zip(rows, row_patterns)):
        if len(row) != 5:
            errors.append(f"Row {i+1}: must be 5 characters, got {len(row)}")
        elif not re.fullmatch(pat, row):
            errors.append(f"Row {i+1} '{row}' does not match pattern: {pat}")
    return errors

def validate_columns(rows, col_patterns):
    errors = []
    for j, pat in enumerate(col_patterns):
        col = "".join(rows[i][j] for i in range(5))
        if not re.fullmatch(pat, col):
            errors.append(f"Column {j+1} '{col}' does not match pattern: {pat}")
    return errors

def display_clues(row_patterns, col_patterns):
    """Display all row and column regex clues."""
    print("Row clues:", file=sys.stderr)
    for i, p in enumerate(row_patterns):
        print(f"  Row {i+1}: {p}", file=sys.stderr)
    print("Column clues:", file=sys.stderr)
    for j, p in enumerate(col_patterns):
        print(f"  Col {j+1}: {p}", file=sys.stderr)

def main():
    board_path = get_board_path()
    row_patterns, col_patterns = load_board(board_path)
    display_clues(row_patterns, col_patterns)
    row_regexes = [re.compile(p) for p in row_patterns]
    col_regexes = [re.compile(p) for p in col_patterns]

    if sys.stdin.isatty():
        rows = []
        for i in range(5):
            while True:
                try:
                    line = input(f"Row {i+1} (5 chars): ").strip()
                except EOFError:
                    sys.exit(1)
                if len(line) != 5:
                    continue
                if not row_regexes[i].fullmatch(line):
                    continue
                rows.append(line)
                break
    else:
        rows = [line.strip() for line in sys.stdin if line.strip()][:5]
        if len(rows) != 5:
            print("Error: need exactly 5 rows", file=sys.stderr)
            sys.exit(1)
        for i, row in enumerate(rows):
            if len(row) != 5:
                print(f"Error: row {i+1} must be 5 characters", file=sys.stderr)
                sys.exit(1)
            if not row_regexes[i].fullmatch(row):
                print(f"Error: row {i+1} '{row}' does not match pattern", file=sys.stderr)
                sys.exit(1)

    col_errors = validate_columns(rows, col_patterns)
    if col_errors:
        for e in col_errors:
            print(e, file=sys.stderr)
        sys.exit(1)

    for row in rows:
        print(row)
    sys.exit(0)

if __name__ == "__main__":
    main()
'''

with open("/app/crossword_cli.py", "w") as f:
    f.write(cli_source)
PYTHON_CLI
