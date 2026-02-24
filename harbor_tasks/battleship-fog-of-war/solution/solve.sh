#!/bin/bash
set -euo pipefail

# Create the agent file
cat << 'EOF' > /app/output/battleship_fog_of_war_agent.py
from __future__ import annotations

import subprocess
import sys
import random


class BattleshipFogOfWarAgent:
    """Battleship agent that plays against AI opponent with ship relocation mechanics.
    
    Strategy:
    - Accumulate hits on ships while delaying sinking them
    - Track when 3 ships are sunk (relocation window opens)
    - After relocation window (2 turns after 3 ships sunk), confidently sink remaining ships
    - Detect relocation if expected sinks don't occur
    - Shot budget management (150 shots max)
    """

    def __init__(self) -> None:
        # Fixed ship lengths for standard Battleship
        self.ship_lengths = [5, 4, 3, 3, 2]
        self.rows = 10
        self.cols = 10
        self.max_shots = 150

    def _parse_response(self, response: str) -> tuple[int, str]:
        """Parse opponent response and return board value code and raw response."""
        response = response.strip().upper()
        if response == "HIT":
            return 100, "HIT"
        elif response == "MISS":
            return 0, "MISS"
        elif response == "WON":
            return 200, "WON"
        elif response == "LOST":
            return -100, "LOST"
        else:
            # Try to parse as distance (1-5)
            try:
                dist = int(response)
                if 1 <= dist <= 5:
                    return dist, response
            except ValueError:
                pass
            return 0, "MISS"  # Default to miss if unclear

    def _count_sunk_ships(self, board):
        """Count how many ships are fully sunk based on hits and ship lengths.
        
        Heuristic: Group adjacent hits and count groups that match ship lengths.
        """
        # Collect all hit cells
        hit_cells = set()
        for r in range(self.rows):
            for c in range(self.cols):
                if board[r][c] == 100:
                    hit_cells.add((r, c))
        
        if not hit_cells:
            return 0
        
        # Group hits by connectivity (adjacent hits likely same ship)
        visited = set()
        ship_groups = []
        
        for cell in hit_cells:
            if cell in visited:
                continue
            # BFS to find connected hit cells (likely same ship)
            group = []
            queue = [cell]
            visited.add(cell)
            
            while queue:
                r, c = queue.pop(0)
                group.append((r, c))
                # Check orthogonal neighbors only (ships are horizontal or vertical)
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    if (0 <= nr < self.rows and 0 <= nc < self.cols and 
                        (nr, nc) in hit_cells and (nr, nc) not in visited):
                        visited.add((nr, nc))
                        queue.append((nr, nc))
            
            ship_groups.append(group)
        
        # Count groups that match ship lengths (likely fully sunk ships)
        sunk_count = 0
        remaining_lengths = list(self.ship_lengths)
        
        for group in ship_groups:
            group_size = len(group)
            if group_size in remaining_lengths:
                sunk_count += 1
                remaining_lengths.remove(group_size)
        
        return sunk_count
    
    def _build_uncertainty_grid(self, board):
        """Build uncertainty grid tracking confidence for each cell."""
        uncertainty = [[0.5] * self.cols for _ in range(self.rows)]
        
        # Use distance hints (truthful) to increase confidence
        for r in range(self.rows):
            for c in range(self.cols):
                v = board[r][c]
                if v == 100:  # Known hit
                    uncertainty[r][c] = 1.0
                elif v == 0:  # Known miss
                    uncertainty[r][c] = 0.0
                elif 1 <= v <= 5:
                    # Distance hint - increase confidence in nearby cells
                    dist = v
                    for dr in range(-dist, dist + 1):
                        for dc in range(-dist, dist + 1):
                            if abs(dr) + abs(dc) == dist:
                                nr, nc = r + dr, c + dc
                                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                                    if board[nr][nc] == -1:
                                        uncertainty[nr][nc] = min(1.0, uncertainty[nr][nc] + 0.2)
        
        # Prioritize cells adjacent to hits (to accumulate damage, not sink)
        for r in range(self.rows):
            for c in range(self.cols):
                if board[r][c] == 100:
                    # Increase confidence in adjacent cells
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < self.rows and 0 <= nc < self.cols:
                            if board[nr][nc] == -1:
                                uncertainty[nr][nc] = min(1.0, uncertainty[nr][nc] + 0.3)
        
        return uncertainty

    def _select_target(self, board, shot_set, sunk_count, relocation_window_passed):
        """Select next target using strategy: accumulate hits, delay sinking."""
        uncertainty = self._build_uncertainty_grid(board)
        
        # Strategy: Before relocation window, prioritize accumulating hits on ships
        # After relocation window, we can confidently complete ships
        
        # Find cells adjacent to hits (to accumulate damage on ships)
        adjacent_to_hits = []
        for r in range(self.rows):
            for c in range(self.cols):
                if board[r][c] == 100:  # Hit cell
                    # Check adjacent cells
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < self.rows and 0 <= nc < self.cols and
                            (nr, nc) not in shot_set and board[nr][nc] == -1):
                            adjacent_to_hits.append((nr, nc, uncertainty[nr][nc]))
        
        # If we have adjacent targets, prioritize them (accumulate hits)
        if adjacent_to_hits and not relocation_window_passed:
            adjacent_to_hits.sort(key=lambda x: x[2], reverse=True)
            return (adjacent_to_hits[0][0], adjacent_to_hits[0][1])
        
        # Find cells with high uncertainty (likely ships) that haven't been shot
        candidates = []
        for r in range(self.rows):
            for c in range(self.cols):
                if (r, c) not in shot_set and board[r][c] == -1:
                    candidates.append((r, c, uncertainty[r][c]))
        
        if not candidates:
            return None
        
        # Sort by uncertainty (high confidence of ship presence)
        candidates.sort(key=lambda x: x[2], reverse=True)
        
        # Prefer cells with high uncertainty
        best_candidates = [c for c in candidates if c[2] >= 0.5]
        if best_candidates:
            return (best_candidates[0][0], best_candidates[0][1])
        
        # Fallback: target cells near distance hints
        for r in range(self.rows):
            for c in range(self.cols):
                if board[r][c] >= 1 and board[r][c] <= 5:
                    dist = board[r][c]
                    for dr in range(-dist, dist + 1):
                        for dc in range(-dist, dist + 1):
                            if abs(dr) + abs(dc) == dist:
                                nr, nc = r + dr, c + dc
                                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                                    if (nr, nc) not in shot_set and board[nr][nc] == -1:
                                        return (nr, nc)
        
        # Final fallback: random unexplored cell
        unexplored = [(r, c) for r in range(self.rows) for c in range(self.cols)
                     if (r, c) not in shot_set and board[r][c] == -1]
        if unexplored:
            return random.choice(unexplored)
        
        return None

    def play_match(self, opponent_path: str, seed: int) -> dict:
        """Play a single match against the opponent program."""
        # Initialize board (-1 = unknown, 0 = miss, 1-5 = distance, 100 = hit)
        board = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
        shots = []
        shot_set = set()  # Track all shots to avoid duplicates
        moves = 0
        outcome = "lost"
        sunk_count = 0  # Track number of sunk ships
        three_ships_sunk_turn = None  # When 3 ships were sunk
        relocation_window_passed = False  # Whether relocation window has passed
        
        # Spawn opponent process
        try:
            proc = subprocess.Popen(
                [sys.executable, opponent_path, str(seed)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
        except Exception as e:
            return {
                "seed": seed,
                "shots": shots,
                "outcome": "lost",
                "moves": moves
            }
        
        try:
            while moves < self.max_shots:
                # Select target based on strategy
                target = self._select_target(board, shot_set, sunk_count, relocation_window_passed)
                if target is None:
                    break
                
                row, col = target
                
                # Avoid duplicate shots
                if (row, col) in shot_set:
                    # Find another target
                    unexplored = [(r, c) for r in range(self.rows) for c in range(self.cols)
                                 if (r, c) not in shot_set and board[r][c] == -1]
                    if unexplored:
                        row, col = random.choice(unexplored)
                    else:
                        break
                
                shots.append([row, col])
                shot_set.add((row, col))
                moves += 1
                
                # Send shot to opponent
                try:
                    proc.stdin.write(f"{row} {col}\n")
                    proc.stdin.flush()
                except Exception:
                    break
                
                # Read response
                try:
                    response = proc.stdout.readline()
                    if not response:
                        break
                except Exception:
                    break
                
                # Parse response and update board
                code, raw_response = self._parse_response(response)
                
                if code == 200:  # WON
                    outcome = "won"
                    board[row][col] = 100
                    break
                elif code == -100:  # LOST
                    break
                else:
                    # Update board with response
                    board[row][col] = code
                
                # Track sunk ships (heuristic based on hit groups)
                current_sunk = self._count_sunk_ships(board)
                if current_sunk > sunk_count:
                    sunk_count = current_sunk
                    # Check if 3 ships are now sunk
                    if three_ships_sunk_turn is None and sunk_count >= 3:
                        three_ships_sunk_turn = moves
                
                # Check if relocation window has passed (2 turns after 3 ships sunk)
                if (three_ships_sunk_turn is not None and 
                    moves >= three_ships_sunk_turn + 2):
                    relocation_window_passed = True
                    
        finally:
            try:
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                proc.terminate()
                proc.wait(timeout=1)
            except Exception:
                pass
        
        return {
            "seed": seed,
            "shots": shots,
            "outcome": outcome,
            "moves": moves
        }
EOF

# Create the main script
cat << 'EOF' > /app/output/battleship_fog_of_war_main.py
#!/usr/bin/env python3
import json
import sys
import os

# Add /app/output to path for imports
sys.path.insert(0, '/app/output')

from battleship_fog_of_war_agent import BattleshipFogOfWarAgent

def main():
    agent = BattleshipFogOfWarAgent()
    matches = []
    
    # Run 15 matches with seeds 0-14
    for seed in range(15):
        result = agent.play_match("/app/opponent.py", seed)
        matches.append(result)
    
    # Calculate average moves
    total_moves = sum(m["moves"] for m in matches)
    avg_moves = total_moves / len(matches) if matches else 0.0
    
    # Write output
    output = {
        "matches": matches,
        "average_moves": round(avg_moves, 2),
        "total_matches": len(matches)
    }
    
    with open("/app/shots.json", "w") as f:
        json.dump(output, f, indent=2)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
EOF

chmod +x /app/output/battleship_fog_of_war_main.py

