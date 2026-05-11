"""Flask API serving regex crossword board clues (6x7 grid)."""

import json
import os
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

ROW_PATTERNS = [
    r"[RA](A|E)[V\s]\1[NG]+\1",
    r"[SHI\s]+.{2}",
    r"(FO|UL|ED)*[DAN\s]+",
    r"[TORM]+ST(U|\s|N|K)*",
    r"(F|N)(.)[RUNT]+\2[CL]*",
    r"\s[URM]*[ERD]{3,}",
]
COL_PATTERNS = [
    r"[RQ\s]*(N|U|M|\s){3,}",
    r"(N|I|E)[HOLE]{2,}A(M|N)",
    r"[VIT]{2}[T\s]?(STU|PLO)+",
    r"(E|\s)(A|S|K)*.U?[FR]",
    r"(F|A|N)(\s)\1\2[RIF](K|D)+",
    r"(G|A|\s)(DU|F|SET)+[WAE]+",
    r"[ASK]?(LR|EO|\sN)+",
]

ROWS = 6
COLS = 7
BOARD_OVERRIDE_ENV = "REGEX_CROSSWORD_BOARD_OVERRIDE"


def _default_board():
    return {
        "row_patterns": ROW_PATTERNS,
        "col_patterns": COL_PATTERNS,
        "rows": ROWS,
        "cols": COLS,
    }


def _current_board():
    override_path = os.environ.get(BOARD_OVERRIDE_ENV)
    if not override_path:
        return _default_board()

    path = Path(override_path)
    if not path.exists():
        return _default_board()

    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return {
        "row_patterns": data["row_patterns"],
        "col_patterns": data["col_patterns"],
        "rows": data["rows"],
        "cols": data["cols"],
    }


@app.route("/health")
def health():
    """Health check endpoint for server readiness."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/board")
def get_board():
    """Return full board definition with row and column regex patterns."""
    return jsonify(_current_board())


@app.route("/api/cell")
def get_cell():
    """Return row and col regex for a given cell (row, col)."""
    board = _current_board()
    row = request.args.get("row", type=int)
    col = request.args.get("col", type=int)
    if (
        row is None
        or col is None
        or row < 0
        or row >= board["rows"]
        or col < 0
        or col >= board["cols"]
    ):
        return jsonify({"error": "Invalid row or col"}), 400
    return jsonify({
        "row_regex": board["row_patterns"][row],
        "col_regex": board["col_patterns"][col],
    })


@app.route("/api/solve")
def solve():
    """The app server owns the working /api/solve endpoint."""
    return jsonify({"error": "Solve is implemented by the web app server"}), 501


def main():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
