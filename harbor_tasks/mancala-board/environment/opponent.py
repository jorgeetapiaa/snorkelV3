#!/usr/bin/env python3
"""
Mancala opponent program for mancala-board task.
Reads board state from stdin and returns pit selection via stdout.
Can also be imported as a module.

Uses very weak strategy: always picks leftmost legal pit.
"""

import sys


def apply_move_simulation(board, move, player):
    """
    Simulate a move and return (new_board, extra_turn, game_over).
    Classic Mancala rules: basic capture and extra turns.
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
    
    # Sow stones counter-clockwise
    pos = start
    while stones > 0:
        pos = (pos + 1) % 14
        if pos == opp_store:
            continue
        game_copy[pos] += 1
        stones -= 1
    
    last_in_store = (pos == own_store)
    
    # Basic capture: land in empty pit on your side -> capture opposite
    if (not last_in_store) and (pos in own_pits) and game_copy[pos] == 1:
        opp_pos = 12 - pos
        if 0 <= opp_pos < 14 and opp_pos not in own_pits and opp_pos not in [own_store, opp_store]:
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
            remaining0 = sum(game_copy[0:6])
            game_copy[6] += remaining0
            for i in range(0, 6):
                game_copy[i] = 0
        if not side1_empty:
            remaining1 = sum(game_copy[7:13])
            game_copy[13] += remaining1
            for i in range(7, 13):
                game_copy[i] = 0
        
        # Positional scoring: bonus for stones in rightmost pits
        for p in [0, 1]:
            if p == 0:
                pits_start = 0
                store_idx = 6
            else:
                pits_start = 7
                store_idx = 13
            
            bonus = 0
            for i in range(6):
                pit_idx = pits_start + i
                stones_in_pit = game_copy[pit_idx]
                if i == 5:  # Rightmost pit
                    bonus += stones_in_pit * 1
                elif i == 4:  # Second rightmost
                    bonus += int(stones_in_pit * 0.5)
            
            game_copy[store_idx] += bonus
    
    extra_turn = last_in_store and not game_over
    return game_copy, extra_turn, game_over


def select_pit_greedy(board, player=1):
    """
    Very weak opponent strategy: always picks leftmost legal pit.
    This is predictable and exploitable by a strong agent.
    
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
    
    # Very weak strategy: always pick leftmost pit (minimum index)
    return min(legal)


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
