Milestone 3 -- Solver

Implement /app/solver.py as a constraint-satisfaction solver that finds a 6×7 grid satisfying all row and column regex patterns.

Running python3 /app/solver.py must print JSON to stdout with this schema:

```json
{
  "rows": [
    ".......",
    ".......",
    ".......",
    ".......",
    ".......",
    "......."
  ]
}
```

The rows value must be a list of exactly 6 strings, and each string must be exactly 7 characters long.

Use full-string regex matching (equivalent to re.fullmatch()). The character set includes letters and space (regex \s).
