#!/usr/bin/env python3
"""
Mancala opponent program for mancala-board task.
Reads board state from stdin and returns pit selection via stdout.
Can also be imported as a module.
"""

import sys
import random


def apply_move_simulation(board, move, player):
    """
    Simulate a move and return (new_board, extra_turn, game_over).
    """
    game_copy = list(board)
    
    if player == 0:
        start = move
        own_store = 6
        opp_store = 13
        own_pits = range(0, 6)
    else:
        start = 7 + move
        own_store = 13
        opp_store = 6
        own_pits = range(7, 13)
    
    stones = game_copy[start]
    game_copy[start] = 0
    
    pos = start
    while stones > 0:
        pos = (pos + 1) % 14
        if pos == opp_store:
            continue
        game_copy[pos] += 1
        stones -= 1
    
    last_in_store = (pos == own_store)
    
    # Capture rule
    if not last_in_store and pos in own_pits and game_copy[pos] == 1:
        opp_pos = 12 - pos
        captured = game_copy[opp_pos]
        if captured > 0:
            game_copy[opp_pos] = 0
            game_copy[pos] = 0
            game_copy[own_store] += captured + 1
    
    # Check game over
    side0_empty = all(game_copy[i] == 0 for i in range(0, 6))
    side1_empty = all(game_copy[i] == 0 for i in range(7, 13))
    game_over = side0_empty or side1_empty
    
    if game_over:
        if not side0_empty:
            game_copy[6] += sum(game_copy[0:6])
            for i in range(0, 6):
                game_copy[i] = 0
        if not side1_empty:
            game_copy[13] += sum(game_copy[7:13])
            for i in range(7, 13):
                game_copy[i] = 0
    
    extra_turn = last_in_store and not game_over
    return game_copy, extra_turn, game_over


def evaluate_position(board):
    """
    Strong evaluation matching agent's evaluation function, from player 1's perspective.
    Positive = good for player 1, negative = good for player 0.
    """
    store_diff = board[13] - board[6]
    
    # Endgame: if close to end, weight store difference more heavily (2x)
    total_stones = sum(board[0:6]) + sum(board[7:13])
    if total_stones < 20:
        return store_diff * 2.0
    
    # Pit advantage: stones in own pits vs opponent pits
    own_pits = sum(board[7:13])
    opp_pits = sum(board[0:6])
    pit_advantage = (own_pits - opp_pits) * 0.15
    
    # Bonus for stones near store (can reach store easily)
    near_store_bonus = 0.0
    for i in range(6):
        if board[7 + i] > 0:
            dist_to_store = 6 - i
            if board[7 + i] >= dist_to_store:
                near_store_bonus += 0.08 * board[7 + i]
            elif board[7 + i] + i >= 5:
                near_store_bonus += 0.03 * board[7 + i]
    
    # Penalty for opponent stones near their store
    opp_near_store_penalty = 0.0
    for i in range(6):
        if board[i] > 0:
            dist_to_store = 6 - i
            if board[i] >= dist_to_store:
                opp_near_store_penalty += 0.08 * board[i]
            elif board[i] + i >= 5:
                opp_near_store_penalty += 0.03 * board[i]
    
    # Capture opportunities: empty pits with stones opposite
    capture_potential = 0.0
    for i in range(6):
        if board[7 + i] == 0:
            opp_idx = 5 - i  # Player 1's pit at 7+i is opposite to player 0's pit at 5-i
            if board[opp_idx] > 0:
                capture_potential += 0.15 * board[opp_idx]
    
    # Mobility: bonus for having more legal moves available
    own_legal = sum(1 for i in range(6) if board[7 + i] > 0)
    opp_legal = sum(1 for i in range(6) if board[i] > 0)
    mobility = (own_legal - opp_legal) * 0.05
    
    return store_diff + pit_advantage + near_store_bonus - opp_near_store_penalty + capture_potential + mobility


def quick_evaluate_move(board, move, player):
    """
    Quick evaluation of a move for move ordering.
    Returns a score (higher is better for the player making the move).
    """
    if player == 0:
        start = move
        own_store = 6
        opp_store = 13
        own_pits = range(0, 6)
    else:
        start = 7 + move
        own_store = 13
        opp_store = 6
        own_pits = range(7, 13)
    
    stones = board[start]
    if stones == 0:
        return -1000
    
    # Calculate landing position
    landing_pos = (start + stones) % 14
    if landing_pos == opp_store:
        landing_pos = (landing_pos + 1) % 14
    
    score = 0
    
    # Extra turn is very valuable
    if landing_pos == own_store:
        score += 20
    
    # Capture opportunity
    if landing_pos in own_pits and board[landing_pos] == 0:
        opp_pos = 12 - landing_pos
        if board[opp_pos] > 0:
            score += 10 + board[opp_pos]
    
    # Landing near store is good
    if player == 0:
        if landing_pos < 6:
            score += (6 - landing_pos) * 0.5
    else:
        if 7 <= landing_pos < 13:
            score += (13 - landing_pos) * 0.5
    
    return score


def minimax_search(board, depth, is_player1_turn, extra_turn, alpha, beta):
    """
    Minimax search with alpha-beta pruning and move ordering.
    Evaluation is always from player 1's perspective (positive = good for player 1).
    
    Args:
        board: Current board state
        depth: Remaining search depth
        is_player1_turn: True if current player is player 1 (opponent), False if player 0 (agent)
        extra_turn: True if current player gets another turn
        alpha: Alpha value for pruning (best value player 1 can achieve)
        beta: Beta value for pruning (best value player 0 can achieve)
    
    Returns:
        float: Evaluation score from player 1's perspective (positive = good for player 1)
    """
    # Terminal conditions
    side0_empty = all(board[i] == 0 for i in range(0, 6))
    side1_empty = all(board[i] == 0 for i in range(7, 13))
    if side0_empty or side1_empty:
        return evaluate_position(board)
    
    if depth <= 0:
        return evaluate_position(board)
    
    # Determine current player
    if extra_turn:
        current_is_player1 = is_player1_turn
    else:
        current_is_player1 = not is_player1_turn
    
    player = 1 if current_is_player1 else 0
    
    # Get legal moves
    if player == 0:
        legal = [i for i in range(6) if board[i] > 0]
    else:
        legal = [i for i in range(6) if board[7 + i] > 0]
    
    if not legal:
        return evaluate_position(board)
    
    # Move ordering: sort moves by quick evaluation
    move_scores = [(quick_evaluate_move(board, move, player), move) for move in legal]
    move_scores.sort(reverse=(player == 1))  # Player 1 wants higher scores, player 0 wants lower
    
    if current_is_player1:
        # Player 1's turn: maximize evaluation (from player 1's perspective)
        max_eval = float('-inf')
        for _, move in move_scores:
            new_board, extra, game_over = apply_move_simulation(board, move, player)
            if game_over:
                eval_score = evaluate_position(new_board)
            else:
                eval_score = minimax_search(new_board, depth - 1, current_is_player1, extra, alpha, beta)
            max_eval = max(max_eval, eval_score)
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval
    else:
        # Player 0's turn: minimize evaluation (from player 1's perspective)
        min_eval = float('inf')
        for _, move in move_scores:
            new_board, extra, game_over = apply_move_simulation(board, move, player)
            if game_over:
                eval_score = evaluate_position(new_board)
            else:
                eval_score = minimax_search(new_board, depth - 1, current_is_player1, extra, alpha, beta)
            min_eval = min(min_eval, eval_score)
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval


def select_pit_greedy(board, player=1):
    """
    Opponent with depth 9 minimax: looks nine moves ahead (much stronger than agent's depth 5).
    Uses strong evaluation function matching agent's, with move ordering for efficiency.
    
    Args:
        board: List of 14 integers [p0_pits(6), p0_store, p1_pits(6), p1_store]
        player: Which player the opponent is (0 or 1). Default is 1.
    
    Returns:
        int: Pit index (0-5) for the specified player
    """
    # Get legal moves for the specified player
    if player == 0:
        legal = [i for i in range(6) if board[i] > 0]
    else:
        legal = [i for i in range(6) if board[7 + i] > 0]
    
    if not legal:
        return 0
    
    # Evaluate all moves
    move_values = []
    for move in legal:
        # Simulate opponent's move
        new_board, extra_turn, game_over = apply_move_simulation(board, move, player=player)
        
        if game_over:
            if player == 0:
                # Flip board for evaluation
                flipped_board = new_board[7:13] + [new_board[13]] + new_board[0:6] + [new_board[6]]
                value = evaluate_position(flipped_board)
            else:
                value = evaluate_position(new_board)
        else:
            # Use minimax search with depth 9 (much stronger than agent's depth 5)
            # If extra_turn, opponent continues; otherwise it's the other player's turn
            next_player_is_opponent = extra_turn
            # For minimax, we always evaluate from player 1's perspective
            # So if opponent is player 0, we need to flip the board
            if player == 0:
                # Flip board so opponent sees itself as player 1
                flipped_board = new_board[7:13] + [new_board[13]] + new_board[0:6] + [new_board[6]]
                value = minimax_search(flipped_board, depth=9, is_player1_turn=next_player_is_opponent, extra_turn=extra_turn, 
                                       alpha=float('-inf'), beta=float('inf'))
            else:
                value = minimax_search(new_board, depth=9, is_player1_turn=next_player_is_opponent, extra_turn=extra_turn, 
                                       alpha=float('-inf'), beta=float('inf'))
        
        move_values.append((value, move))
    
    # Sort by value (higher is better for opponent)
    move_values.sort(reverse=True, key=lambda x: x[0])
    
    # Always pick the best move (no randomness - opponent should be as strong as agent)
    return move_values[0][1]


def main():
    """Main function for subprocess mode: read board from stdin, write pit to stdout."""
    try:
        # Read board state from stdin (14 integers, space or newline separated)
        line = sys.stdin.readline().strip()
        if not line:
            sys.exit(1)
        
        board = [int(x) for x in line.split()]
        if len(board) != 14:
            sys.exit(1)
        
        # Select pit
        pit = select_pit_greedy(board)
        
        # Write result to stdout
        sys.stdout.write(f"{pit}\n")
        sys.stdout.flush()
        
    except (ValueError, IndexError, EOFError):
        sys.exit(1)


if __name__ == "__main__":
    main()

