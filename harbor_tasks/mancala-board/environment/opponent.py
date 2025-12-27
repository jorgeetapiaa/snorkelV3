#!/usr/bin/env python3
"""
Mancala opponent program for mancala-board task.
Reads board state from stdin and returns pit selection via stdout.
Can also be imported as a module.

Uses minimax search with limited depth (2-3 plies) for strategic play.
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


def evaluate_position(board, player):
    """
    Evaluate board position from given player's perspective.
    Returns positive value if position is good for the player.
    Enhanced evaluation with more strategic factors.
    """
    if player == 0:
        own_store = board[6]
        opp_store = board[13]
        own_pits = board[0:6]
        opp_pits = board[7:13]
    else:
        own_store = board[13]
        opp_store = board[6]
        own_pits = board[7:13]
        opp_pits = board[0:6]
    
    # Store difference (most important)
    store_diff = own_store - opp_store
    
    # Pit advantage (stones in pits) - weighted by proximity to store
    own_pits_weighted = 0.0
    for i in range(6):
        if own_pits[i] > 0:
            # Stones closer to store are more valuable
            weight = 1.0 + (6 - i) * 0.15
            own_pits_weighted += own_pits[i] * weight
    
    opp_pits_weighted = 0.0
    for i in range(6):
        if opp_pits[i] > 0:
            weight = 1.0 + (6 - i) * 0.15
            opp_pits_weighted += opp_pits[i] * weight
    
    pit_advantage = (own_pits_weighted - opp_pits_weighted) * 0.2
    
    # Capture opportunities: empty pits with stones opposite
    capture_potential = 0.0
    for i in range(6):
        if own_pits[i] == 0:
            opp_idx = 5 - i
            if opp_pits[opp_idx] > 0:
                # More valuable captures are worth more
                capture_potential += opp_pits[opp_idx] * 0.5
    
    # Extra turn potential: stones that can reach store
    extra_turn_potential = 0.0
    for i in range(6):
        if own_pits[i] > 0:
            dist_to_store = 6 - i
            if own_pits[i] >= dist_to_store:
                extra_turn_potential += 0.4
    
    # Defensive positioning: pits with exactly 2 stones (protected)
    defensive_value = 0.0
    for i in range(6):
        if own_pits[i] == 2:
            defensive_value += 0.15
    
    # Mobility: having more legal moves is good
    own_moves = sum(1 for i in range(6) if own_pits[i] > 0)
    opp_moves = sum(1 for i in range(6) if opp_pits[i] > 0)
    mobility = (own_moves - opp_moves) * 0.1
    
    # Endgame consideration: if one side is nearly empty, value remaining stones highly
    own_total = sum(own_pits)
    opp_total = sum(opp_pits)
    if own_total < 5 or opp_total < 5:
        if own_total < opp_total:
            endgame_bonus = own_total * 0.3
        else:
            endgame_bonus = -opp_total * 0.3
    else:
        endgame_bonus = 0.0
    
    return store_diff * 2.5 + pit_advantage + capture_potential + extra_turn_potential + defensive_value + mobility + endgame_bonus


def minimax(board, depth, player, maximizing, alpha=float('-inf'), beta=float('inf')):
    """
    Minimax search with alpha-beta pruning.
    
    Args:
        board: List of 14 integers representing game state
        depth: Remaining search depth
        player: Current player (0 or 1)
        maximizing: True if maximizing player's turn, False otherwise
        alpha: Alpha value for pruning
        beta: Beta value for pruning
    
    Returns:
        float: Best evaluation from current player's perspective
    """
    # Terminal conditions
    side0_empty = all(board[i] == 0 for i in range(0, 6))
    side1_empty = all(board[i] == 0 for i in range(7, 13))
    if side0_empty or side1_empty:
        # Game over - evaluate final position (make a copy to avoid modifying original)
        final_board = board[:]
        if not side0_empty:
            final_board[6] += sum(final_board[0:6])
            for i in range(0, 6):
                final_board[i] = 0
        if not side1_empty:
            final_board[13] += sum(final_board[7:13])
            for i in range(7, 13):
                final_board[i] = 0
        
        # Apply positional scoring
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
                stones = final_board[pit_idx]
                if i == 5:
                    bonus += stones * 1
                elif i == 4:
                    bonus += int(stones * 0.5)
            final_board[store_idx] += bonus
        
        return evaluate_position(final_board, player)
    
    if depth <= 0:
        return evaluate_position(board, player)
    
    # Get legal moves
    if player == 0:
        legal = [i for i in range(6) if board[i] > 0]
    else:
        legal = [i for i in range(6) if board[7 + i] > 0]
    
    if not legal:
        return evaluate_position(board, player)
    
    if maximizing:
        max_eval = float('-inf')
        for move in legal:
            new_board, extra_turn, _ = apply_move_simulation(board[:], move, player)
            if extra_turn:
                # Same player continues
                eval_score = minimax(new_board, depth - 1, player, True, alpha, beta)
            else:
                # Opponent's turn
                eval_score = minimax(new_board, depth - 1, 1 - player, False, alpha, beta)
            max_eval = max(max_eval, eval_score)
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = float('inf')
        for move in legal:
            new_board, extra_turn, _ = apply_move_simulation(board[:], move, player)
            if extra_turn:
                # Same player continues
                eval_score = minimax(new_board, depth - 1, player, False, alpha, beta)
            else:
                # Opponent's turn
                eval_score = minimax(new_board, depth - 1, 1 - player, True, alpha, beta)
            min_eval = min(min_eval, eval_score)
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval


def select_pit_greedy(board, player=1):
    """
    Minimax opponent strategy with increased depth (5 plies).
    More strategic and challenging, but still beatable by a strong agent with deeper search.
    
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
    
    # Use minimax with depth 5 (more strategic and challenging)
    search_depth = 5
    best_move = legal[0]
    best_value = float('-inf')
    
    # Move ordering: try better moves first for better alpha-beta pruning
    def quick_eval_move(move):
        """Quick evaluation of move's immediate value for ordering."""
        new_board, extra_turn, _ = apply_move_simulation(board[:], move, player)
        score = 0
        if extra_turn:
            score += 30
        
        # Check if move captures by comparing board states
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
        
        # Simulate where last stone lands
        stones = board[start]
        pos = start
        for _ in range(stones):
            pos = (pos + 1) % 14
            if pos == opp_store:
                pos = (pos + 1) % 14
        
        # Check if this move resulted in a capture (store increased)
        store_before = board[own_store]
        store_after = new_board[own_store]
        if store_after > store_before:
            captured = store_after - store_before - 1  # -1 for the capturing stone
            score += 20 + captured * 3
        
        # Prefer moves from pits closer to store
        score += (6 - move) * 0.5
        return score
    
    # Sort moves by immediate value (best first)
    move_scores = [(quick_eval_move(move), move) for move in legal]
    move_scores.sort(reverse=True)
    
    alpha = float('-inf')
    beta = float('inf')
    
    for _, move in move_scores:
        new_board, extra_turn, _ = apply_move_simulation(board[:], move, player)
        # From this player's perspective, we're maximizing
        if extra_turn:
            value = minimax(new_board, search_depth - 1, player, True, alpha, beta)
        else:
            value = minimax(new_board, search_depth - 1, 1 - player, False, alpha, beta)
        if value > best_value:
            best_value = value
            best_move = move
        
        alpha = max(alpha, value)
        if beta <= alpha:
            break  # Alpha-beta pruning
    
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
