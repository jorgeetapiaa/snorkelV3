# Solver contract

File: /app/solver.py
Run via: python3 /app/solver.py

Prints JSON to stdout with a top-level rows key containing exactly six strings of seven characters each.

Uses full-string regex matching (equivalent to re.fullmatch).
Character set: letters and space (regex \s).

# Runtime

- Python interpreter: the `python3` on `PATH` (Python 3.13, as installed in the image).
- The solver fetches the board from the clues API at http://127.0.0.1:5000/api/board and prints its JSON result to stdout.
- The solver must terminate and print its JSON within the verifier's per-test timeout.
