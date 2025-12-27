#!/bin/bash
set -euo pipefail

cat << 'EOF' > /app/output/mancala_agent.py
import numpy as np


class MancalaAgent:
    """
    Mancala agent using alpha-beta search with heuristic evaluation.
    
    The agent uses alpha-beta pruning to search game trees efficiently,
    with a heuristic that considers store difference, pit advantage, and
    capture opportunities. Evaluation is from player 0's perspective.
    """

    def __init__(self):
        self.search_depth = 3  # Search depth for agent
        self.max_depth = 10

    def select_pit(self, board):
        """
        Select the best pit to play using alpha-beta search.
        
        Args:
            board: List/array of 14 integers representing game state
                   [p0_pits(6), p0_store, p1_pits(6), p1_store]
        
        Returns:
            int: Pit index (0-5) for player 0
        """
        board_arr = np.array(board, dtype=np.int32)
        
        # Determine which player we are by checking which side has legal moves
        side0_has_stones = np.any(board_arr[0:6] > 0)
        side1_has_stones = np.any(board_arr[7:13] > 0)
        
        if side0_has_stones:
            player = 0
            legal = [i for i in range(6) if board_arr[i] > 0]
        elif side1_has_stones:
            player = 1
            legal = [i for i in range(6) if board_arr[7 + i] > 0]
        else:
            return 0
        
        if not legal:
            return 0

        best_move = legal[0]
        best_value = float('-inf')
        alpha = float('-inf')
        beta = float('inf')

        # Try moves in order of immediate value (move ordering for better pruning)
        move_scores = []
        for move in legal:
            score = self._quick_evaluate_move(board_arr, move, player)
            move_scores.append((score, move))
        move_scores.sort(reverse=True)

        # Initialize protected pits (pits with exactly 2 stones are protected)
        protected_pits = set()
        for p in [0, 1]:
            for i in range(6):
                pit_idx = i if p == 0 else (7 + i)
                if board_arr[pit_idx] == 2:
                    protected_pits.add((p, i))
        
        for _, move in move_scores:
            new_board, extra_turn, new_protected = self._apply_move(board_arr.copy(), move, player=player, protected_pits=protected_pits.copy())
            # After agent's move: if extra_turn, next player is still agent (maximizing=True)
            # Otherwise, next player is opponent (maximizing=False)
            maximizing = True  # Agent always maximizes from its perspective
            value = self._alpha_beta(new_board, self.search_depth - 1, maximizing, extra_turn, alpha, beta, new_protected)
            
            if value > best_value:
                best_value = value
                best_move = move
            
            alpha = max(alpha, value)
            if beta <= alpha:
                break

        return best_move

    def _alpha_beta(self, board, depth, maximizing, extra_turn, alpha, beta, protected_pits=None):
        """
        Alpha-beta search with proper extra turn handling.
        Evaluation is from player 0's perspective (positive = good for player 0).
        
        Args:
            board: 14-slot numpy array
            depth: Remaining search depth
            maximizing: True if current player is maximizing (player 0), False if player 1
            extra_turn: True if current player gets another turn
            alpha: Alpha value for pruning
            beta: Beta value for pruning
            protected_pits: Set of (player, pit_index) tuples for defensive moves
        
        Returns:
            float: Evaluation score from player 0's perspective
        """
        if protected_pits is None:
            protected_pits = set()
        # Check game over first
        side0_empty = np.all(board[0:6] == 0)
        side1_empty = np.all(board[7:13] == 0)
        if side0_empty or side1_empty:
            # Game ended, sweep remaining stones
            if not side0_empty:
                board[6] += np.sum(board[0:6])
                board[0:6] = 0
            if not side1_empty:
                board[13] += np.sum(board[7:13])
                board[7:13] = 0
            return self._evaluate(board)
        
        # Terminal conditions
        if depth <= 0:
            return self._evaluate(board)

        # Determine current player
        # If extra_turn is True, the same player who just moved continues
        # If extra_turn is False, it's the other player's turn
        if extra_turn:
            current_player = 0 if maximizing else 1
        else:
            # Switch to the other player
            current_player = 1 if maximizing else 0
            maximizing = not maximizing

        # Get legal moves
        if current_player == 0:
            legal = [i for i in range(6) if board[i] > 0]
        else:
            legal = [i for i in range(6) if board[7 + i] > 0]

        if not legal:
            return self._evaluate(board)

        # Move ordering: try better moves first
        move_scores = []
        for move in legal:
            score = self._quick_evaluate_move(board, move, current_player)
            move_scores.append((score, move))
        move_scores.sort(reverse=(current_player == 0))

        if maximizing:
            max_eval = float('-inf')
            for _, move in move_scores:
                new_board, extra, new_protected = self._apply_move(board.copy(), move, current_player, protected_pits.copy())
                # After maximizing player's move: if extra, still maximizing; else it's opponent's turn (minimizing)
                next_maximizing = True if extra else False
                eval_score = self._alpha_beta(new_board, depth - 1, next_maximizing, extra, alpha, beta, new_protected)
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for _, move in move_scores:
                new_board, extra, new_protected = self._apply_move(board.copy(), move, current_player, protected_pits.copy())
                # After minimizing player's move: if extra, still minimizing; else it's agent's turn (maximizing)
                next_maximizing = False if extra else True
                eval_score = self._alpha_beta(new_board, depth - 1, next_maximizing, extra, alpha, beta, new_protected)
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            return min_eval

    def _apply_move(self, board, move, player, protected_pits=None):
        """
        Apply a move and return new board state, whether extra turn was earned, and updated protected pits.
        
        Args:
            board: 14-slot numpy array (will be modified)
            move: Pit index (0-5) for the player
            player: 0 or 1
            protected_pits: Set of (player, pit_index) tuples for defensive moves
        
        Returns:
            tuple: (new_board, extra_turn, new_protected_pits)
        """
        if protected_pits is None:
            protected_pits = set()
        
        # Clear old protections for current player (they expire after one turn)
        protected_pits = {(p, pi) for (p, pi) in protected_pits if p != player}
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

        stones = int(board[start])
        board[start] = 0

        pos = start
        while stones > 0:
            pos = (pos + 1) % 14
            if pos == opp_store:
                continue
            board[pos] += 1
            stones -= 1

        last_in_store = (pos == own_store)

        # Capture rule with defensive moves check
        if not last_in_store and pos in own_pits and board[pos] == 1:
            # Check if this pit is protected (defensive moves rule)
            pit_index = pos if player == 0 else (pos - 7)
            is_protected = (player, pit_index) in protected_pits
            
            if not is_protected:
                opp_pos = 12 - pos
                captured = int(board[opp_pos])
                if captured > 0:
                    board[opp_pos] = 0
                    board[pos] = 0
                    board[own_store] += captured + 1

        # Check game end
        side0_empty = np.all(board[0:6] == 0)
        side1_empty = np.all(board[7:13] == 0)
        if side0_empty or side1_empty:
            if not side0_empty:
                board[6] += np.sum(board[0:6])
                board[0:6] = 0
                # Apply positional scoring for player 0
                # (already swept, but we account for it in evaluation)
            if not side1_empty:
                board[13] += np.sum(board[7:13])
                board[7:13] = 0
                # Apply positional scoring for player 1
                # (already swept, but we account for it in evaluation)
        
        # Defensive moves: Mark pits with exactly 2 stones as protected
        new_protected = protected_pits.copy()
        for i in range(6):
            if player == 0:
                pit_idx = i
            else:
                pit_idx = 7 + i
            
            if board[pit_idx] == 2:
                new_protected.add((player, i))

        return board, last_in_store and not (side0_empty or side1_empty), new_protected

    def _evaluate(self, board):
        """
        Heuristic evaluation function from player 0's perspective.
        Positive = good for player 0, negative = good for player 1.
        
        Considers:
        - Store difference (most important)
        - Pit advantage (stones in pits)
        - Capture potential
        - Positional factors (stones near store)
        - Endgame considerations
        """
        store_diff = float(board[6] - board[13])  # Player 0's perspective
        
        # Pit advantage: stones in own pits vs opponent pits
        # Weighted by proximity to store (stones closer to store are more valuable)
        own_pits_weighted = 0.0
        for i in range(6):
            if board[i] > 0:
                weight = 1.0 + (6 - i) * 0.1
                own_pits_weighted += board[i] * weight
        
        opp_pits_weighted = 0.0
        for i in range(6):
            if board[7 + i] > 0:
                weight = 1.0 + (6 - i) * 0.1
                opp_pits_weighted += board[7 + i] * weight
        
        pit_advantage = (own_pits_weighted - opp_pits_weighted) * 0.25
        
        # Endgame: if one side is empty, value remaining stones highly
        # Also account for positional scoring bonuses
        side0_empty = np.all(board[0:6] == 0)
        side1_empty = np.all(board[7:13] == 0)
        if side0_empty or side1_empty:
            remaining_bonus = 0.0
            positional_bonus = 0.0
            if side0_empty:
                # Opponent's stones will be swept and get positional bonus
                remaining_bonus = -float(np.sum(board[7:13])) * 0.3
                # Positional scoring: rightmost pits get bonus
                for i in range(6):
                    stones = board[7 + i]
                    if i == 5:  # Rightmost
                        positional_bonus -= stones * 1.0
                    elif i == 4:  # Second rightmost
                        positional_bonus -= stones * 0.5
            else:
                # Our stones will be swept and get positional bonus
                remaining_bonus = float(np.sum(board[0:6])) * 0.3
                # Positional scoring: rightmost pits get bonus
                for i in range(6):
                    stones = board[i]
                    if i == 5:  # Rightmost
                        positional_bonus += stones * 1.0
                    elif i == 4:  # Second rightmost
                        positional_bonus += stones * 0.5
            return store_diff * 5.0 + remaining_bonus + positional_bonus
        
        # Bonus for stones near store (can reach store easily)
        near_store_bonus = 0.0
        for i in range(6):
            if board[i] > 0:
                dist_to_store = 6 - i
                if board[i] >= dist_to_store:
                    near_store_bonus += 0.12 * board[i]
                elif board[i] + i >= 5:
                    near_store_bonus += 0.05 * board[i]
        
        # Penalty for opponent stones near their store
        opp_near_store_penalty = 0.0
        for i in range(6):
            if board[7 + i] > 0:
                dist_to_store = 6 - i
                if board[7 + i] >= dist_to_store:
                    opp_near_store_penalty += 0.12 * board[7 + i]
                elif board[7 + i] + i >= 5:
                    opp_near_store_penalty += 0.05 * board[7 + i]
        
        # Capture opportunities: empty pits with stones opposite
        capture_potential = 0.0
        for i in range(6):
            if board[i] == 0:
                opp_idx = 7 + (5 - i)
                if board[opp_idx] > 0:
                    capture_potential += 0.4 * board[opp_idx]
        
        # Mobility: having more legal moves is good
        own_moves = sum(1 for i in range(6) if board[i] > 0)
        opp_moves = sum(1 for i in range(6) if board[7 + i] > 0)
        mobility = (own_moves - opp_moves) * 0.1
        
        # Store difference is most important - weight it heavily
        base_eval = store_diff * 3.5
        return base_eval + pit_advantage + near_store_bonus - opp_near_store_penalty + capture_potential + mobility

    def _quick_evaluate_move(self, board, move, player):
        """
        Quick evaluation of a move's immediate value for move ordering.
        """
        if player == 0:
            if board[move] == 0:
                return -1000
            stones = board[move]
            score = 0
            
            # Will it reach store? (extra turn)
            if stones >= (6 - move):
                score += 40
            
            # Will it capture?
            landing_pos = move
            stones_remaining = stones
            while stones_remaining > 0:
                landing_pos = (landing_pos + 1) % 14
                if landing_pos == 13:
                    continue
                stones_remaining -= 1
            
            if landing_pos < 6 and board[landing_pos] == 0:
                opp_pos = 12 - landing_pos
                captured = board[opp_pos]
                if captured > 0:
                    score += 30 + captured * 3
            
            if landing_pos < 6 and board[landing_pos] == 0:
                score += 3
            
            score += (6 - move) * 0.5
            return score
        else:
            if board[7 + move] == 0:
                return -1000
            stones = board[7 + move]
            score = 0
            
            if stones >= (6 - move):
                score += 40
            
            landing_pos = 7 + move
            stones_remaining = stones
            while stones_remaining > 0:
                landing_pos = (landing_pos + 1) % 14
                if landing_pos == 6:
                    continue
                stones_remaining -= 1
            
            if 7 <= landing_pos < 13 and board[landing_pos] == 0:
                opp_pos = 12 - landing_pos
                captured = board[opp_pos]
                if captured > 0:
                    score += 30 + captured * 3
            
            if 7 <= landing_pos < 13 and board[landing_pos] == 0:
                score += 3
            
            score += (6 - move) * 0.5
            return score
EOF

chmod +x /app/output/mancala_agent.py
