#!/bin/bash
set -euo pipefail

# Create the agent file
cat << 'EOF' > /app/output/battleship_fog_of_war_agent.py
from __future__ import annotations

import subprocess
import sys
import random


class BattleshipFogOfWarAgent:
    """Battleship agent that plays against deceptive AI opponent with fog-of-war mechanics.
    
    Handles:
    - Deceptive feedback (false HITs/MISSes)
    - Ship relocation every other turn
    - Uncertainty tracking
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

    def _build_uncertainty_grid(self, board, shot_history):
        """Build uncertainty grid tracking confidence for each cell."""
        uncertainty = [[0.5] * self.cols for _ in range(self.rows)]
        
        # Process shot history to reconcile deceptive feedback
        for (r, c), responses in shot_history.items():
            if len(responses) == 1:
                # Single shot - moderate confidence
                if responses[0] == "HIT":
                    uncertainty[r][c] = 0.7  # Likely hit, but could be false
                elif responses[0] == "MISS":
                    uncertainty[r][c] = 0.3  # Likely miss, but could be false
            else:
                # Multiple shots at same cell - reconcile
                hit_count = sum(1 for resp in responses if resp == "HIT")
                miss_count = sum(1 for resp in responses if resp == "MISS")
                
                if hit_count > miss_count:
                    uncertainty[r][c] = 0.8  # More likely hit
                elif miss_count > hit_count:
                    uncertainty[r][c] = 0.2  # More likely miss
                else:
                    uncertainty[r][c] = 0.5  # Ambiguous
        
        # Use distance hints (truthful) to increase confidence
        for r in range(self.rows):
            for c in range(self.cols):
                v = board[r][c]
                if 1 <= v <= 5:
                    # Distance hint - increase confidence in nearby cells
                    for dr in range(-v, v + 1):
                        for dc in range(-v, v + 1):
                            if abs(dr) + abs(dc) == v:
                                nr, nc = r + dr, c + dc
                                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                                    if board[nr][nc] == -1:
                                        uncertainty[nr][nc] = min(1.0, uncertainty[nr][nc] + 0.1)
        
        return uncertainty

    def _select_target(self, board, shot_history, shot_set):
        """Select next target using uncertainty tracking and heuristics."""
        uncertainty = self._build_uncertainty_grid(board, shot_history)
        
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
        best_candidates = [c for c in candidates if c[2] >= 0.6]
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
        """Play a single match against the deceptive opponent program."""
        # Initialize board (-1 = unknown, 0 = miss, 1-5 = distance, 100 = hit)
        board = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
        shots = []
        shot_set = set()  # Track all shots to avoid duplicates
        shot_history = {}  # Track responses for each cell (for reconciliation)
        moves = 0
        outcome = "lost"
        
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
                # Select target
                target = self._select_target(board, shot_history, shot_set)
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
                
                # Track response history for this cell
                if (row, col) not in shot_history:
                    shot_history[(row, col)] = []
                shot_history[(row, col)].append(raw_response)
                
                if code == 200:  # WON
                    outcome = "won"
                    board[row][col] = 100
                    break
                elif code == -100:  # LOST
                    break
                else:
                    # Update board with response (may be deceptive)
                    # We'll reconcile later using shot_history
                    board[row][col] = code
                    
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

