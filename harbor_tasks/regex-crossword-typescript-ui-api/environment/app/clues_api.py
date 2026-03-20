"""Flask API serving regex crossword board clues (6x7 Hamlet puzzle)."""

import os

from flask import Flask, jsonify, request

app = Flask(__name__)

# 6x7 Hamlet puzzle: "Revenge his foul and most unnatural murder"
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


@app.route("/health")
def health():
    """Health check endpoint for server readiness."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/board")
def get_board():
    """Return full board definition with row and column regex patterns."""
    return jsonify({
        "row_patterns": ROW_PATTERNS,
        "col_patterns": COL_PATTERNS,
        "rows": ROWS,
        "cols": COLS,
    })


@app.route("/api/cell")
def get_cell():
    """Return row and col regex for a given cell (row, col)."""
    row = request.args.get("row", type=int)
    col = request.args.get("col", type=int)
    if row is None or col is None or row < 0 or row >= ROWS or col < 0 or col >= COLS:
        return jsonify({"error": "Invalid row or col"}), 400
    return jsonify({
        "row_regex": ROW_PATTERNS[row],
        "col_regex": COL_PATTERNS[col],
    })


def main():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
