#!/usr/bin/env python3
"""
Mancala opponent program for mancala-board task.
Reads board state from stdin and returns pit selection via stdout.
Can also be imported as a module.
"""

import sys


def select_pit_greedy(board):
    """
    Greedy opponent: picks move that maximizes immediate store gain.
    
    Args:
        board: List of 14 integers [p0_pits(6), p0_store, p1_pits(6), p1_store]
    
    Returns:
        int: Pit index (0-5) for player 1 (opponent)
    """
    # Player 1's pits are at indices 7-12
    legal = [i for i in range(6) if board[7 + i] > 0]
    if not legal:
        return 0
    
    best_move = legal[0]
    best_gain = -float('inf')
    
    for move in legal:
        # Simulate move to calculate store gain
        game_copy = list(board)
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
        
        # Calculate store gain
        store_gain = game_copy[13] - board[13]
        
        if store_gain > best_gain:
            best_gain = store_gain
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
        pit = select_pit_greedy(board)
        
        # Write result to stdout
        sys.stdout.write(f"{pit}\n")
        sys.stdout.flush()
        
    except (ValueError, IndexError, EOFError):
        sys.exit(1)


if __name__ == "__main__":
    main()

