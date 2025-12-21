#!/usr/bin/env python3
"""
Mancala opponent program for mancala-board task.
Reads board state from stdin and returns pit selection via stdout.
Can also be imported as a module.

Uses simple greedy strategy.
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


def select_pit_greedy(board, player=1):
    """
    Simple greedy opponent strategy.
    
    Args:
        board: List of 14 integers [p0_pits(6), p0_store, p1_pits(6), p1_store]
        player: Which player the opponent is (0 or 1). Default is 1.
    
    Returns:
        int: Pit index (0-5) for the specified player
    """
    # Seed random for reproducibility based on board state
    board_hash = hash(tuple(board))
    random.seed(board_hash)
    
    # Get legal moves for the specified player
    if player == 0:
        legal = [i for i in range(6) if board[i] > 0]
    else:
        legal = [i for i in range(6) if board[7 + i] > 0]
    
    if not legal:
        return 0
    
    # Greedy: pick move that maximizes immediate store gain
    best_move = legal[0]
    best_score = -float('inf')
    for move in legal:
        new_board, extra_turn, game_over = apply_move_simulation(board, move, player=player)
        if player == 0:
            score = new_board[6] - board[6]  # Store difference
        else:
            score = new_board[13] - board[13]  # Store difference
        if extra_turn:
            score += 3  # Bonus for extra turn
        if score > best_score:
            best_score = score
            best_move = move
    return best_move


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
        pit = select_pit_greedy(board, player=1)
        
        # Write result to stdout
        sys.stdout.write(f"{pit}\n")
        sys.stdout.flush()
        
    except (ValueError, IndexError, EOFError):
        sys.exit(1)


if __name__ == "__main__":
    main()
