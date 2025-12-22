#!/bin/bash
set -euo pipefail

# Create the agent file
cat << 'EOF' > /app/output/battleship_shot_agent.py
from __future__ import annotations

import subprocess
import sys


class BattleshipShotAgent:
    """Battleship agent that plays against terminal opponent using probabilistic heatmap.
    
    Uses a probability heatmap to select targets. The heatmap is built by
    enumerating all possible ship placements consistent with current knowledge
    (hits, misses, and near-miss distances).
    """

    def __init__(self) -> None:
        # Fixed ship lengths for standard Battleship
        self.ship_lengths = [5, 4, 3, 3, 2]
        self.rows = 10
        self.cols = 10

    def _parse_response(self, response: str) -> int:
        """Parse opponent response and return board value code."""
        response = response.strip().upper()
        if response == "HIT":
            return 100
        elif response == "MISS":
            return 0
        elif response == "WON":
            return 200  # Special code for game won
        elif response == "LOST":
            return -100  # Special code for game lost
        else:
            # Try to parse as distance (1-5)
            try:
                dist = int(response)
                if 1 <= dist <= 5:
                    return dist
            except ValueError:
                pass
            return 0  # Default to miss if unclear

    def _build_heatmap(self, board):
        """Build probability heatmap from current board state."""
        rows = self.rows
        cols = self.cols
        
        # Collect information about current knowledge
        hits = []          # (r, c) with value 100
        near = []          # (r, c, d) with 1 <= d <= 5
        wide = []          # (r, c) with value 0
        unknowns = []      # (r, c) with value -1

        for r in range(rows):
            for c in range(cols):
                v = board[r][c]
                if v == -1:
                    unknowns.append((r, c))
                elif v == 100:
                    hits.append((r, c))
                elif 1 <= v <= 5:
                    near.append((r, c, v))
                elif v == 0:
                    wide.append((r, c))

        if not unknowns:
            return None, []

        # Cells diagonally adjacent to a hit cannot contain ships (no diagonal touching)
        blocked_diag = [[False] * cols for _ in range(rows)]
        for hr, hc in hits:
            for dr in (-1, 1):
                for dc in (-1, 1):
                    rr = hr + dr
                    cc = hc + dc
                    if 0 <= rr < rows and 0 <= cc < cols and board[rr][cc] == -1:
                        blocked_diag[rr][cc] = True

        # Prefer cells orthogonally adjacent to hits to finish ships quickly
        adj_candidates = []
        if hits:
            seen_adj = set()
            for hr, hc in hits:
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    rr = hr + dr
                    cc = hc + dc
                    if 0 <= rr < rows and 0 <= cc < cols:
                        if board[rr][cc] == -1 and not blocked_diag[rr][cc]:
                            if (rr, cc) not in seen_adj:
                                seen_adj.add((rr, cc))
                                adj_candidates.append((rr, cc))

        # Build probability heatmap from all hypothetical ship placements
        heat = [[0.0] * cols for _ in range(rows)]
        any_valid = False

        # Enumerate all possible ship placements consistent with current knowledge
        for length in self.ship_lengths:
            # Horizontal placements
            max_c_h = cols - length + 1
            for r in range(rows):
                for c in range(max_c_h):
                    # Check if segment is valid
                    ok_segment = True
                    for k in range(length):
                        v = board[r][c + k]
                        if v != -1 and v != 100:
                            ok_segment = False
                            break
                        if blocked_diag[r][c + k]:
                            ok_segment = False
                            break
                    if not ok_segment:
                        continue

                    # Check consistency with near-miss clues
                    c_start = c
                    c_end = c + length - 1
                    valid = True
                    match_score = 0

                    for nr, nc, dval in near:
                        dr = abs(nr - r)
                        if nc < c_start:
                            dc = c_start - nc
                        elif nc > c_end:
                            dc = nc - c_end
                        else:
                            dc = 0
                        dist = dr + dc
                        if dist < dval:
                            valid = False
                            break
                        if dist == dval:
                            match_score += 1
                    if not valid:
                        continue

                    # Check consistency with wide misses
                    for wr, wc in wide:
                        dr = abs(wr - r)
                        if wc < c_start:
                            dc = c_start - wc
                        elif wc > c_end:
                            dc = wc - c_end
                        else:
                            dc = 0
                        dist = dr + dc
                        if dist <= 5:
                            valid = False
                            break
                    if not valid:
                        continue

                    # This placement is valid - add to heatmap
                    any_valid = True
                    weight = 1.0 + match_score * 0.5
                    for k in range(length):
                        heat[r][c + k] += weight

            # Vertical placements
            max_r_v = rows - length + 1
            for c in range(cols):
                for r in range(max_r_v):
                    # Check if segment is valid
                    ok_segment = True
                    for k in range(length):
                        v = board[r + k][c]
                        if v != -1 and v != 100:
                            ok_segment = False
                            break
                        if blocked_diag[r + k][c]:
                            ok_segment = False
                            break
                    if not ok_segment:
                        continue

                    # Check consistency with near-miss clues
                    r_start = r
                    r_end = r + length - 1
                    valid = True
                    match_score = 0

                    for nr, nc, dval in near:
                        dc = abs(nc - c)
                        if nr < r_start:
                            dr = r_start - nr
                        elif nr > r_end:
                            dr = nr - r_end
                        else:
                            dr = 0
                        dist = dr + dc
                        if dist < dval:
                            valid = False
                            break
                        if dist == dval:
                            match_score += 1
                    if not valid:
                        continue

                    # Check consistency with wide misses
                    for wr, wc in wide:
                        dc = abs(wc - c)
                        if wr < r_start:
                            dr = r_start - wr
                        elif wr > r_end:
                            dr = wr - r_end
                        else:
                            dr = 0
                        dist = dr + dc
                        if dist <= 5:
                            valid = False
                            break
                    if not valid:
                        continue

                    # This placement is valid - add to heatmap
                    any_valid = True
                    weight = 1.0 + match_score * 0.5
                    for k in range(length):
                        heat[r + k][c] += weight

        return heat, adj_candidates if adj_candidates else unknowns

    def _select_target(self, board):
        """Select next target using heatmap and heuristics."""
        heat, candidates = self._build_heatmap(board)
        
        if heat is None:
            return None
        
        # Collect near-miss constraints for filtering
        near = []
        for r in range(self.rows):
            for c in range(self.cols):
                v = board[r][c]
                if 1 <= v <= 5:
                    near.append((r, c, v))
        
        # Use adjacency to hits if available, otherwise all unknowns
        best_pos = None
        best_score = -1.0
        
        # Collect hits for exception checking
        hits_list = []
        for r in range(self.rows):
            for c in range(self.cols):
                if board[r][c] == 100:
                    hits_list.append((r, c))
        
        for r, c in candidates:
            # Check if this cell violates any near-miss constraints
            # Exception: allow violations if cell is adjacent to a HIT
            # (because we know there's a ship at the HIT and need to finish it)
            is_adjacent_to_hit = False
            for hr, hc in hits_list:
                if abs(hr - r) + abs(hc - c) == 1:
                    is_adjacent_to_hit = True
                    break
            
            violates_constraint = False
            violating_constraint = None
            if not is_adjacent_to_hit:
                for nr, nc, dval in near:
                    dist = abs(nr - r) + abs(nc - c)
                    if dist < dval:
                        violates_constraint = True
                        violating_constraint = (nr, nc, dval, dist)
                        break
            
            # Skip cells that violate constraints (unless adjacent to HIT)
            if violates_constraint:
                continue
            
            if heat[r][c] > best_score:
                best_score = heat[r][c]
                best_pos = (r, c)
        
        if best_pos is not None and best_score > 0:
            return best_pos
        
        # Fallback heuristic when heatmap doesn't give clear preference
        best_score = -10**9
        best_pos = None
        
        hits = []
        for r in range(self.rows):
            for c in range(self.cols):
                v = board[r][c]
                if v == 100:
                    hits.append((r, c))
        
        for r, c in candidates:
            # Check if this cell violates any near-miss constraints
            # Exception: allow violations if cell is adjacent to a HIT
            # (because we know there's a ship at the HIT and need to finish it)
            is_adjacent_to_hit = False
            for hr, hc in hits:
                if abs(hr - r) + abs(hc - c) == 1:
                    is_adjacent_to_hit = True
                    break
            
            violates_constraint = False
            violating_constraint = None
            if not is_adjacent_to_hit:
                for nr, nc, dval in near:
                    dist = abs(nr - r) + abs(nc - c)
                    if dist < dval:
                        violates_constraint = True
                        violating_constraint = (nr, nc, dval, dist)
                        break
            
            # Skip cells that violate constraints (unless adjacent to HIT)
            if violates_constraint:
                continue
            
            score = 0
            
            # Checkerboard pattern for efficient coverage
            if ((r + c) & 1) == 0:
                score += 2
            
            # Prefer cells near hits
            if hits:
                min_dh = 10**6
                for hr, hc in hits:
                    d = abs(hr - r) + abs(hc - c)
                    if d < min_dh:
                        min_dh = d
                score += max(0, 6 - min_dh)
            
            # Prefer cells near near-miss clues (but not too close - already filtered above)
            if near:
                min_dn = 10**6
                best_dval = None
                for nr, nc, dval in near:
                    d = abs(nr - r) + abs(nc - c)
                    if d < min_dn:
                        min_dn = d
                        best_dval = dval
                # Prefer cells at exactly the near-miss distance (most likely to contain ship)
                if best_dval is not None and min_dn == best_dval:
                    score += 5
                else:
                    score += max(0, 6 - min_dn)
            
            if score > best_score:
                best_score = score
                best_pos = (r, c)
        
        return best_pos if best_pos is not None else candidates[0] if candidates else (0, 0)

    def play_match(self, opponent_path: str, seed: int) -> dict:
        """Play a single match against the opponent program."""
        # Initialize board
        board = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
        shots = []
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
            while moves < 150:  # Safety limit
                # Select target
                target = self._select_target(board)
                if target is None:
                    break
                
                row, col = target
                shots.append([row, col])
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
                code = self._parse_response(response)
                
                if code == 200:  # WON
                    outcome = "won"
                    board[row][col] = 100
                    break
                elif code == -100:  # LOST
                    break
                else:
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
cat << 'EOF' > /app/output/battleship_shot_main.py
#!/usr/bin/env python3
import json
import sys

# Add /app/output to path for imports
sys.path.insert(0, '/app/output')

from battleship_shot_agent import BattleshipShotAgent

def main():
    agent = BattleshipShotAgent()
    matches = []
    
    # Run 250 matches with seeds 0-249
    for seed in range(250):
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

chmod +x /app/output/battleship_shot_main.py

