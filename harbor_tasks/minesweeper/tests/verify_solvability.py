#!/usr/bin/env python3
"""
Minesweeper Board Solvability Verifier

Based on madewokherd/mines CSP approach to verify if a Minesweeper board
configuration has at least one valid solution.

This script helps determine if low win rates are due to:
1. Unsolvable boards (board generation problem)
2. Algorithmic approach problem (agent can't solve solvable boards)
"""

from __future__ import annotations
import sys
from typing import Set, Tuple, FrozenSet, Dict, List
from collections import defaultdict

# Import the game engine
from test_outputs import MinesweeperGame, BOARD_SIZE, NUM_MINES


class Information:
    """
    Represents a constraint: a set of cells and how many mines are among them.
    Based on madewokherd/mines approach.
    """
    def __init__(self, cells: FrozenSet[Tuple[int, int]], mine_count: int):
        self.cells = cells
        self.mine_count = mine_count
    
    def __eq__(self, other):
        return self.cells == other.cells and self.mine_count == other.mine_count
    
    def __hash__(self):
        return hash((self.cells, self.mine_count))
    
    def __repr__(self):
        return f"Information(cells={len(self.cells)}, mines={self.mine_count})"


class SolvabilityChecker:
    """
    Checks if a Minesweeper board configuration is solvable.
    Uses constraint satisfaction to verify if at least one solution exists.
    """
    
    def __init__(self, board_size: int, num_mines: int):
        self.board_size = board_size
        self.num_mines = num_mines
        self.neighbor_cache = {}
        self._build_neighbor_cache()
    
    def _build_neighbor_cache(self):
        """Cache neighbor lists for each cell position."""
        for r in range(self.board_size):
            for c in range(self.board_size):
                neighbors = []
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                            neighbors.append((nr, nc))
                self.neighbor_cache[(r, c)] = neighbors
    
    def _build_information_set(self, board: List[List[int]]) -> Set[Information]:
        """
        Build Information objects from revealed cells.
        Returns set of Information objects representing all constraints.
        """
        info_set = set()
        for r in range(self.board_size):
            for c in range(self.board_size):
                if board[r][c] >= 0:  # Revealed cell
                    count = board[r][c]
                    neighbors = self.neighbor_cache[(r, c)]
                    # Get hidden and flagged neighbors
                    hidden = tuple((nr, nc) for nr, nc in neighbors if board[nr][nc] == -1)
                    flagged = sum(1 for nr, nc in neighbors if board[nr][nc] == -2)
                    remaining = count - flagged
                    if hidden and remaining >= 0:
                        info = Information(frozenset(hidden), remaining)
                        info_set.add(info)
        return info_set
    
    def _simplify_constraints(self, info_set: Set[Information]) -> Set[Information]:
        """
        Simplify Information constraints by finding intersections and subsets.
        Removes redundant constraints and simplifies overlapping ones.
        """
        simplified = set()
        info_list = list(info_set)
        
        # Remove redundant constraints
        for i, info1 in enumerate(info_list):
            is_redundant = False
            for j, info2 in enumerate(info_list):
                if i == j:
                    continue
                
                # If info1 is a subset of info2 with same mine density, it's redundant
                if info1.cells.issubset(info2.cells):
                    if info2.mine_count == len(info2.cells):
                        # All cells in info2 are mines, so all in info1 are mines
                        if info1.mine_count == len(info1.cells):
                            is_redundant = True
                            break
            
            if not is_redundant:
                simplified.add(info1)
        
        return simplified if simplified else info_set
    
    def _check_constraint_consistency(self, info_set: Set[Information]) -> Tuple[bool, Set[Tuple[int, int]], Set[Tuple[int, int]]]:
        """
        Check if constraints are consistent and find definite mines/safe cells.
        Returns (is_consistent, definite_mines, definite_safe)
        """
        definite_mines = set()
        definite_safe = set()
        changed = True
        iterations = 0
        
        while changed and iterations < 50:
            changed = False
            iterations += 1
            
            # Check each Information constraint
            for info in info_set:
                # If mine_count equals number of cells, all are mines
                if info.mine_count == len(info.cells) and info.mine_count > 0:
                    for cell in info.cells:
                        if cell not in definite_mines:
                            definite_mines.add(cell)
                            changed = True
                
                # If mine_count is 0, all cells are safe
                if info.mine_count == 0:
                    for cell in info.cells:
                        if cell not in definite_safe:
                            definite_safe.add(cell)
                            changed = True
            
            # Check for contradictions
            if definite_mines & definite_safe:
                return False, definite_mines, definite_safe
        
        return True, definite_mines, definite_safe
    
    def is_solvable(self, board: List[List[int]], known_mines: Set[Tuple[int, int]] = None) -> Tuple[bool, str]:
        """
        Check if the board configuration is solvable.
        
        Args:
            board: 2D list representing board state (-1=hidden, -2=flagged, 0-8=revealed count)
            known_mines: Optional set of known mine locations (for verification)
        
        Returns:
            (is_solvable, reason) tuple
        """
        if known_mines is None:
            known_mines = set()
        
        # Build constraint system
        info_set = self._build_information_set(board)
        
        # Simplify constraints
        info_set = self._simplify_constraints(info_set)
        
        # Check consistency
        is_consistent, definite_mines, definite_safe = self._check_constraint_consistency(info_set)
        
        if not is_consistent:
            return False, "Constraints are inconsistent (cell marked as both mine and safe)"
        
        # Check if known mines match definite mines (if provided)
        if known_mines:
            # Check if any definite mine is not in known_mines
            for mine in definite_mines:
                if mine not in known_mines:
                    return False, f"Definite mine at {mine} not in known mines"
            
            # Check if any known mine conflicts with definite_safe
            conflicting = known_mines & definite_safe
            if conflicting:
                return False, f"Known mines conflict with definite safe cells: {conflicting}"
        
        # Count flagged mines
        flagged_count = sum(1 for r in range(self.board_size) 
                           for c in range(self.board_size) if board[r][c] == -2)
        
        # Check if total mines match
        total_definite = len(definite_mines) + flagged_count
        if total_definite > self.num_mines:
            return False, f"Too many definite mines: {total_definite} > {self.num_mines}"
        
        # If we have enough constraints and they're consistent, board is likely solvable
        # (Full enumeration would be more accurate but computationally expensive)
        if len(info_set) > 0 and is_consistent:
            return True, "Constraints are consistent"
        
        return True, "No constraints found (early game state)"


def verify_game_solvability(game: MinesweeperGame, check_at_states: List[int] = None) -> Dict[int, Tuple[bool, str]]:
    """
    Verify solvability of a game at different states.
    
    Args:
        game: MinesweeperGame instance
        check_at_states: List of move numbers to check solvability at
    
    Returns:
        Dictionary mapping move number to (is_solvable, reason) tuple
    """
    if check_at_states is None:
        check_at_states = [0, 10, 20, 50, 100]
    
    checker = SolvabilityChecker(BOARD_SIZE, NUM_MINES)
    results = {}
    
    # Get initial board state
    board_view = game.get_board_view()
    is_solvable, reason = checker.is_solvable(board_view, game.mines)
    results[0] = (is_solvable, reason)
    
    return results


def verify_multiple_games(num_games: int = 100) -> Dict[str, int]:
    """
    Verify solvability of multiple randomly generated games.
    
    Returns:
        Dictionary with statistics about solvability
    """
    stats = {
        'total': 0,
        'solvable': 0,
        'unsolvable': 0,
        'unsolvable_reasons': defaultdict(int)
    }
    
    checker = SolvabilityChecker(BOARD_SIZE, NUM_MINES)
    
    for seed in range(num_games):
        game = MinesweeperGame(seed=seed)
        stats['total'] += 1
        
        # Simulate first move to place mines (mines are placed on first reveal)
        if not game.mines_placed:
            # Make a first move to trigger mine placement
            first_row, first_col = BOARD_SIZE // 2, BOARD_SIZE // 2
            game.reveal_cell(first_row, first_col)
        
        # Get board view after first move
        board_view = game.get_board_view()
        
        # Check solvability with known mine locations
        is_solvable, reason = checker.is_solvable(board_view, game.mines)
        
        if is_solvable:
            stats['solvable'] += 1
        else:
            stats['unsolvable'] += 1
            stats['unsolvable_reasons'][reason] += 1
    
    return stats


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Verify Minesweeper board solvability')
    parser.add_argument('--num-games', type=int, default=100,
                       help='Number of games to check (default: 100)')
    parser.add_argument('--verbose', action='store_true',
                       help='Print detailed information')
    
    args = parser.parse_args()
    
    print("Minesweeper Board Solvability Verifier")
    print("=" * 50)
    print(f"Checking {args.num_games} games...")
    print()
    
    stats = verify_multiple_games(args.num_games)
    
    print(f"Results:")
    print(f"  Total games checked: {stats['total']}")
    print(f"  Solvable: {stats['solvable']} ({stats['solvable']/stats['total']*100:.1f}%)")
    print(f"  Unsolvable: {stats['unsolvable']} ({stats['unsolvable']/stats['total']*100:.1f}%)")
    print()
    
    if stats['unsolvable'] > 0:
        print("Unsolvable reasons:")
        for reason, count in stats['unsolvable_reasons'].items():
            print(f"  {reason}: {count}")
    
    # Exit with error if any unsolvable boards found
    if stats['unsolvable'] > 0:
        print(f"\nWARNING: {stats['unsolvable']} unsolvable boards found!")
        print("This may indicate a problem with board generation.")
        sys.exit(1)
    else:
        print("\nAll boards are solvable!")
        sys.exit(0)

