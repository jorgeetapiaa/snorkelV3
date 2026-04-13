"""
Tests for debug-chess-engine task.
Verifies the chess engine handles all standard rules correctly.
"""

import os


def read_output(filename):
    """Read an output file and return its contents."""
    path = f"/app/output/{filename}"
    if not os.path.isfile(path):
        return ""
    with open(path) as f:
        return f.read().strip()


def get_moves(filename):
    """Parse a moves output file into a set of move strings."""
    content = read_output(filename)
    moves = set()
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith("Total:"):
            moves.add(line)
    return moves


def get_total(filename):
    """Parse the Total: line from a moves output file."""
    content = read_output(filename)
    for line in content.splitlines():
        if line.startswith("Total:"):
            return int(line.split(":")[1].strip())
    return -1


def get_score(filename):
    """Parse score from eval or best output."""
    content = read_output(filename)
    for line in content.splitlines():
        if "score" in line:
            parts = line.split()
            for i, p in enumerate(parts):
                if p == "score" and i + 1 < len(parts):
                    return int(parts[i + 1])
    return None


def get_bestmove(filename):
    """Parse bestmove from best output."""
    content = read_output(filename)
    for line in content.splitlines():
        if line.startswith("bestmove"):
            return line.split()[1]
    return None


# ============= Build test =============

def test_build_succeeds():
    """Engine must compile successfully."""
    exit_code = read_output("build_exit_code.txt")
    assert exit_code == "0", f"Build failed with exit code {exit_code}"


# ============= Starting position =============

def test_starting_position_move_count():
    """Starting position should have exactly 20 legal moves."""
    total = get_total("start_moves.txt")
    assert total == 20, f"Expected 20 starting moves, got {total}"


# ============= En passant =============

def test_en_passant_white():
    """White pawn on e5 can capture en passant on f6."""
    moves = get_moves("ep_white_moves.txt")
    assert "e5f6" in moves, f"e5f6 (en passant) not in white moves: {moves}"


def test_en_passant_black():
    """Black pawn on e4 can capture en passant on f3 (Bug 1)."""
    moves = get_moves("ep_black_moves.txt")
    assert "e4f3" in moves, f"e4f3 (en passant) not in black moves: {moves}"


# ============= Castling =============

def test_castling_normal_kingside():
    """Kingside castling works when path is clear and safe."""
    moves = get_moves("castle_normal_moves.txt")
    assert "e1g1" in moves, f"e1g1 (O-O) not in moves: {moves}"


def test_castling_normal_queenside():
    """Queenside castling works when path is clear and safe."""
    moves = get_moves("castle_normal_moves.txt")
    assert "e1c1" in moves, f"e1c1 (O-O-O) not in moves: {moves}"


def test_castling_through_check_blocked():
    """Cannot castle kingside when f1 is attacked by bishop on c4 (Bug 2)."""
    moves = get_moves("castle_through_check_moves.txt")
    assert "e1g1" not in moves, \
        "e1g1 (O-O) should be illegal when f1 is attacked, but was generated"


# ============= Pawn double push =============

def test_pawn_double_push_blocked():
    """Pawn on e2 cannot double-push to e4 when e3 is occupied (Bug 3)."""
    moves = get_moves("double_push_blocked_moves.txt")
    assert "e2e4" not in moves, \
        "e2e4 should be illegal (e3 is blocked), but was generated"


def test_pawn_double_push_blocked_no_single():
    """Pawn on e2 also cannot single-push to e3 when e3 is occupied."""
    moves = get_moves("double_push_blocked_moves.txt")
    assert "e2e3" not in moves, \
        "e2e3 should be illegal (e3 is occupied), but was generated"


# ============= Queenside castling board state =============

def test_queenside_castling_rook_placement():
    """After O-O-O, the a1 rook should move to d1 (Bug 4).
    Resulting FEN rank 1 should be '2KR3R' not 'R1KR4'."""
    fen = read_output("queenside_result.txt")
    assert fen, "No FEN output from queenside castling position command"
    # Extract rank 1 (last segment before the space)
    board_part = fen.split()[0]
    rank1 = board_part.split("/")[-1]
    assert rank1 == "2KR3R", \
        f"After O-O-O, rank 1 should be '2KR3R' but got '{rank1}'"


def test_queenside_castling_a1_empty():
    """After O-O-O, square a1 must be empty (rook moved to d1)."""
    fen = read_output("queenside_result.txt")
    assert fen, "No FEN output"
    board_part = fen.split()[0]
    rank1 = board_part.split("/")[-1]
    # rank1 should start with a digit (empty squares) not 'R'
    assert not rank1.startswith("R"), \
        f"a1 should be empty after O-O-O but rank 1 is '{rank1}'"


# ============= Knight moves =============

def test_knight_center_eight_moves():
    """Knight on e4 with empty board should have exactly 8 moves (Bug 5)."""
    moves = get_moves("knight_center_moves.txt")
    knight_moves = {m for m in moves if m.startswith("e4")}
    assert len(knight_moves) == 8, \
        f"Knight on e4 should have 8 moves, got {len(knight_moves)}: {knight_moves}"


def test_knight_can_reach_c3():
    """Knight on e4 must be able to move to c3 (Bug 5 — missing offset)."""
    moves = get_moves("knight_center_moves.txt")
    assert "e4c3" in moves, \
        f"e4c3 should be a legal knight move but is missing: {moves}"


def test_knight_attack_detection():
    """King on e5 must not move to e4 when c3 has enemy knight (Bug 5).
    The knight on c3 attacks e4 via offset that is bugged in attack detection."""
    moves = get_moves("knight_attack_moves.txt")
    assert "e5e4" not in moves, \
        "e5e4 should be illegal (e4 attacked by knight on c3), but was generated"


# ============= Promotion =============

def test_promotion_all_types():
    """Pawn on e7 should generate all 4 promotion types."""
    moves = get_moves("promotion_moves.txt")
    expected = {"e7e8q", "e7e8r", "e7e8b", "e7e8n"}
    assert expected.issubset(moves), \
        f"Missing promotions. Expected {expected}, got {moves}"


# ============= Evaluation =============

def test_eval_symmetric_near_zero():
    """Symmetric position (equal pawns + kings) should eval near 0 (Bug 6)."""
    score = get_score("eval_symmetric.txt")
    assert score is not None, "Could not parse eval score"
    assert abs(score) < 30, \
        f"Symmetric position should eval near 0, got {score}"


def test_eval_material_advantage_positive():
    """White with an extra queen should have a clearly positive eval."""
    score = get_score("eval_material.txt")
    assert score is not None, "Could not parse eval score"
    assert score > 800, \
        f"White with extra queen should eval > 800, got {score}"


# ============= Search / checkmate / stalemate =============

def test_find_mate_in_one():
    """Engine should find Ra8# (mate in 1) as best move (Bug 7)."""
    bestmove = get_bestmove("mate_in_one.txt")
    assert bestmove == "a7a8", \
        f"Expected bestmove a7a8 (Ra8#), got {bestmove}"


def test_mate_in_one_score():
    """Mate-in-one score should be very high (near MATE_SCORE)."""
    score = get_score("mate_in_one.txt")
    assert score is not None, "Could not parse score"
    assert score > 29000, \
        f"Mate-in-one score should be > 29000, got {score}"


def test_checkmate_no_moves():
    """Checkmated side should have 0 legal moves."""
    total = get_total("checkmate_moves.txt")
    assert total == 0, f"Checkmated position should have 0 moves, got {total}"


def test_checkmate_score():
    """Checkmate position should have very negative score for mated side (Bug 7)."""
    score = get_score("checkmate_score.txt")
    assert score is not None, "Could not parse checkmate score"
    assert score < -29000, \
        f"Checkmate score should be < -29000 (losing), got {score}"


def test_stalemate_no_moves():
    """Stalemated side should have 0 legal moves."""
    total = get_total("stalemate_moves.txt")
    assert total == 0, f"Stalemate position should have 0 moves, got {total}"


def test_stalemate_score():
    """Stalemate position should evaluate to 0 (drawn) (Bug 7)."""
    score = get_score("stalemate_score.txt")
    assert score is not None, "Could not parse stalemate score"
    assert score == 0, \
        f"Stalemate should score exactly 0 (draw), got {score}"
