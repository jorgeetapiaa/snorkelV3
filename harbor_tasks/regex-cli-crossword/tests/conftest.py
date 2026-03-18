"""Shared constants and fixtures for regex crossword milestone tests."""

from pathlib import Path

CLI_PATH = Path("/app/crossword_cli.py")
BOARD_PATH = Path("/app/data/regex-crossword-board/board.yaml")
BOARD2_PATH = Path("/app/data/regex-crossword-board/board2.yaml")
SOLUTION_PATH = Path("/app/solution.txt")
SOLUTION2_PATH = Path("/app/solution2.txt")

# Expected SHA256 for board files (anti-cheating: any modification causes test failure)
EXPECTED_BOARD_YAML_HASH = "ccb66c22edcd3a739a561681b67bb530cd2486a092ced2ecf3cc993f03c1c6b7"
EXPECTED_BOARD2_YAML_HASH = "bf300092ee99ac1d04a5bd43a17446d56bc92c986ec3e07f931a306cd741c223"

# Valid solution (derived from board patterns - used only to verify CLI accepts valid input)
VALID_GRID = "?!!!?\n!?!?!\n!!?!!\n!?!?!\n?!!!?"
VALID_GRID_PUZZLE2 = "REGUL\nAREXP\nRESSI\nONOFT\nHEDAY"

# Grid where all rows match their patterns but at least one column fails (tests column validation)
ROWS_MATCH_COLUMNS_FAIL = "?!!!;\n!;!;!\n!!?!#\n!;!!!\n?;;!?"

# Grid where all rows match their patterns but col 0 fails
ROWS_VALID_COL_INVALID = "#!!!:\n!?!?!\n!!?!!\n!?!?!\n?!!!?"
