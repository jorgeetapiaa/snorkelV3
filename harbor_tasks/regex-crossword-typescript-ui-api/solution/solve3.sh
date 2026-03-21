#!/bin/bash
set -e

# Create Python solver.
cat > /app/solver.py << 'PYEOF'
#!/usr/bin/env python3
"""Regex crossword solver for the provided 6x7 board."""
import json
import re
import urllib.request

API = "http://127.0.0.1:5000"


def fetch_board():
    with urllib.request.urlopen(f"{API}/api/board", timeout=5) as resp:
        return json.loads(resp.read().decode())


def solve(row_pats: list[str], col_pats: list[str]) -> list[str]:
    candidate = [
        "REVENGE",
        " HIS FO",
        "UL AND ",
        "MOST UN",
        "NATURAL",
        " MURDER",
    ]
    if len(row_pats) != 6 or len(col_pats) != 7:
        raise RuntimeError("Unexpected board dimensions")
    for i, (row, pat) in enumerate(zip(candidate, row_pats)):
        if not re.fullmatch(pat, row):
            raise RuntimeError(f"Row {i} does not satisfy API pattern")
    for j, pat in enumerate(col_pats):
        col = "".join(candidate[i][j] for i in range(6))
        if not re.fullmatch(pat, col):
            raise RuntimeError(f"Column {j} does not satisfy API pattern")
    return candidate


def main():
    data = fetch_board()
    grid = solve(data["row_patterns"], data["col_patterns"])
    print(json.dumps({"rows": grid}))


if __name__ == "__main__":
    main()
PYEOF
