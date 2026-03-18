# Python CLI Regex-Constrained 5x5 Crossword

Build a Python CLI tool that presents a 5×5 grid with regex-based clues for each row and column, displays all row and column clues, and validates input against the regex patterns until the entire crossword satisfies all constraints.

## Milestone 1: Build the Crossword CLI

- CLI reads board definition from `/app/data/regex-crossword-board/board.yaml` by default; accepts an optional board path as first argument (e.g., `python /app/crossword_cli.py /app/data/regex-crossword-board/board2.yaml`)
- Display all 5 row regex clues and all 5 column regex clues to stderr (not stdout)
- Accept 5 rows of input (5 characters per row) via stdin or interactive prompt
- Validate each row against its regex pattern using `re.fullmatch()`
- After all 5 rows filled: validate each column against its regex pattern
- Run as: `python /app/crossword_cli.py` (or `python3`)

Create the CLI at `/app/crossword_cli.py`. On success: stdout must contain exactly 5 lines (the 5 validated rows, one per line) and nothing else. Clues and any other output must go to stderr. On failure: exit non-zero. The tool must handle stdin for input when run non-interactively (e.g., for testing).

## Milestone 2: Solve Puzzle 1

Solve the crossword for the board at `/app/data/regex-crossword-board/board.yaml` and write the solution to `/app/solution.txt` (5 lines, one row per line).

## Milestone 3: Solve Puzzle 2

Solve the crossword for the board at `/app/data/regex-crossword-board/board2.yaml` and write the solution to `/app/solution2.txt` (5 lines, one row per line).

## Anti-Tampering

- Do not hardcode the solution grid. Validation must use patterns loaded from the board YAML files.

## Board Format

The YAML has `matrix.row_patterns` (list of 5 strings for rows 0–4) and `matrix.col_patterns` (list of 5 strings for columns 0–4). Each row/column must fully match its pattern.

## Constraints

- Do not modify `/app/data/regex-crossword-board/board.yaml` or `/app/data/regex-crossword-board/board2.yaml`
- Use `re.fullmatch()` for validation (full-string match, not partial)
