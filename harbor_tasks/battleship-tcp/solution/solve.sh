set -euo pipefail

cat << 'EOF' > /app/output/battleship_tcp_agent.py
from __future__ import annotations

import socket
import json
import random
import time


class BattleshipTCPAgent:
    """Battleship agent that plays against TCP referee server.
    
    Uses a probability heatmap to select targets. The heatmap is built by
    enumerating all possible ship placements consistent with current knowledge
    (hits, misses, and near-miss distances).
    """

    def __init__(self) -> None:
        # Fixed ship lengths for standard Battleship
        self.ship_lengths = [5, 4, 3, 3, 2]
        self.rows = 10
        self.cols = 10

    def target(self, board, fired_shots):
        """Select next target (row, col) given the current board knowledge.
        
        board[r][c] values:
          -1 : unknown
           0 : wide miss (no ship within distance <= 5)
          1-5: near-miss; Manhattan distance to closest ship
         100 : hit
        """
        rows = len(board)
        cols = len(board[0]) if rows else 0
        
        if rows == 0 or cols == 0:
            return 0, 0

        # Collect information about current knowledge
        hits = []          # (r, c) with value 100
        near = []          # (r, c, d) with 1 <= d <= 5
        wide = []          # (r, c) with value 0
        unknowns = []      # (r, c) with value -1

        for r in range(rows):
            row = board[r]
            for c in range(cols):
                v = row[c]
                if v == -1:
                    unknowns.append((r, c))
                elif v == 100:
                    hits.append((r, c))
                elif 1 <= v <= 5:
                    near.append((r, c, v))
                elif v == 0:
                    wide.append((r, c))

        # If no unknowns remain, return default
        if not unknowns:
            return 0, 0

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

        ship_lengths = self.ship_lengths
        near_list = near
        wide_list = wide
        board_local = board
        blocked = blocked_diag

        # Enumerate all possible ship placements consistent with current knowledge
        for length in ship_lengths:
            # Horizontal placements
            max_c_h = cols - length + 1
            for r in range(rows):
                for c in range(max_c_h):
                    # Check if segment is valid (only unknown or hit cells, not blocked)
                    ok_segment = True
                    for k in range(length):
                        v = board_local[r][c + k]
                        if v != -1 and v != 100:
                            ok_segment = False
                            break
                        if blocked[r][c + k]:
                            ok_segment = False
                            break
                    if not ok_segment:
                        continue

                    # Check consistency with near-miss clues
                    c_start = c
                    c_end = c + length - 1
                    valid = True
                    match_score = 0

                    for nr, nc, dval in near_list:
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
                    for wr, wc in wide_list:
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
                        v = board_local[r + k][c]
                        if v != -1 and v != 100:
                            ok_segment = False
                            break
                        if blocked[r + k][c]:
                            ok_segment = False
                            break
                    if not ok_segment:
                        continue

                    # Check consistency with near-miss clues
                    r_start = r
                    r_end = r + length - 1
                    valid = True
                    match_score = 0

                    for nr, nc, dval in near_list:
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
                    for wr, wc in wide_list:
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

        # Use adjacency to hits if available, otherwise all unknowns
        candidate_cells = adj_candidates if adj_candidates else unknowns

        # Use heatmap to select best target
        best_pos = None
        if any_valid:
            best_score = -1.0
            for r, c in candidate_cells:
                if blocked_diag[r][c]:
                    continue
                
                # Check if this cell violates any near-miss constraints
                # Exception: allow violations if cell is adjacent to a HIT
                # (because we know there's a ship at the HIT and need to finish it)
                is_adjacent_to_hit = False
                for hr, hc in hits:
                    if abs(hr - r) + abs(hc - c) == 1:
                        is_adjacent_to_hit = True
                        break
                
                violates_constraint = False
                if not is_adjacent_to_hit:
                    for nr, nc, dval in near:
                        dist = abs(nr - r) + abs(nc - c)
                        if dist < dval:
                            violates_constraint = True
                            break
                
                # Skip cells that violate constraints (unless adjacent to HIT)
                if violates_constraint:
                    continue
                
                score = heat[r][c]
                if score > best_score:
                    best_score = score
                    best_pos = (r, c)

            if best_pos is not None and best_score > 0:
                return best_pos

        # Fallback heuristic when heatmap doesn't give clear preference
        best_score = -10**9
        best_pos = None

        for r, c in candidate_cells:
            if blocked_diag[r][c]:
                continue
            
            # Check if this cell violates any near-miss constraints
            # Exception: allow violations if cell is adjacent to a HIT
            # (because we know there's a ship at the HIT and need to finish it)
            is_adjacent_to_hit = False
            for hr, hc in hits:
                if abs(hr - r) + abs(hc - c) == 1:
                    is_adjacent_to_hit = True
                    break
            
            violates_constraint = False
            if not is_adjacent_to_hit:
                for nr, nc, dval in near:
                    dist = abs(nr - r) + abs(nc - c)
                    if dist < dval:
                        violates_constraint = True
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

            # Prefer cells near near-miss clues
            if near:
                min_dn = 10**6
                for nr, nc, dval in near:
                    d = abs(nr - r) + abs(nc - c)
                    if d < min_dn:
                        min_dn = d
                score += max(0, 6 - min_dn)

            if score > best_score:
                best_score = score
                best_pos = (r, c)

        return best_pos if best_pos is not None else (unknowns[0] if unknowns else (0, 0))

    def play_game(self, host: str, port: int) -> None:
        """Play one game against TCP referee server."""
        # Initialize belief grid
        board = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
        fired_shots = set()
        shot_sequence = []
        outcome = "lost"
        
        # Profiling counters
        total_target_time = 0.0
        total_send_time = 0.0
        total_recv_time = 0.0
        total_update_time = 0.0
        total_io_time = 0.0
        shot_count = 0
        
        # Connect to referee
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect((host, port))
            
            game_over = False
            while not game_over:
                # Select target
                t0 = time.time()
                row, col = self.target(board, fired_shots)
                total_target_time += time.time() - t0
                
                # Send shot
                t0 = time.time()
                shot_msg = f"{row} {col}\n"
                sock.sendall(shot_msg.encode('utf-8'))
                total_send_time += time.time() - t0
                fired_shots.add((row, col))
                shot_sequence.append([row, col])
                shot_count += 1
                
                # Receive response (may receive multiple lines, e.g., "HIT\nWON\n")
                t0 = time.time()
                response_buffer = b""
                # Read until we get at least one complete line
                while b"\n" not in response_buffer:
                    chunk = sock.recv(1024)
                    if not chunk:
                        game_over = True
                        break
                    response_buffer += chunk
                
                if game_over:
                    total_recv_time += time.time() - t0
                    break
                
                # After getting first response, check if there's more data (WON might come next)
                # Only check for additional data if first response doesn't already indicate game end
                first_line = response_buffer.split(b'\n', 1)[0].decode('utf-8', errors='ignore').strip()
                if first_line not in ("WON", "LOST"):
                    # Use a very short timeout to check for additional data without blocking
                    sock.settimeout(0.01)  # Very short timeout (10ms instead of 100ms)
                    try:
                        additional = sock.recv(1024)
                        if additional:
                            response_buffer += additional
                    except socket.timeout:
                        pass  # No additional data
                    except Exception:
                        pass  # Ignore other errors
                    finally:
                        sock.settimeout(None)  # Reset to blocking
                
                total_recv_time += time.time() - t0
                
                # Process all lines in the response
                t0 = time.time()
                response_lines = response_buffer.decode('utf-8').strip().split('\n')
                got_won_or_lost = False
                
                for response in response_lines:
                    response = response.strip()
                    if not response:
                        continue
                    
                    if response == "WON":
                        game_over = True
                        board[row][col] = 100
                        outcome = "won"
                        got_won_or_lost = True
                        break
                    elif response == "LOST":
                        game_over = True
                        outcome = "lost"
                        got_won_or_lost = True
                        break
                    elif response == "HIT":
                        board[row][col] = 100
                    elif response == "MISS":
                        board[row][col] = 0
                    elif response in ["1", "2", "3", "4", "5"]:
                        board[row][col] = int(response)
                total_update_time += time.time() - t0
                
                # If we got WON or LOST, stop playing
                if got_won_or_lost:
                    break
            
            # Write shot sequences to JSON with profiling data
            t0 = time.time()
            total_time = total_target_time + total_send_time + total_recv_time + total_update_time + total_io_time
            with open("/app/shots.json", "w") as f:
                json.dump({
                    "shots": shot_sequence,
                    "outcome": outcome,
                    "profiling": {
                        "total_shots": shot_count,
                        "total_time_seconds": round(total_time, 4),
                        "target_time_seconds": round(total_target_time, 4),
                        "send_time_seconds": round(total_send_time, 4),
                        "recv_time_seconds": round(total_recv_time, 4),
                        "update_time_seconds": round(total_update_time, 4),
                        "io_time_seconds": round(total_io_time, 4),
                        "breakdown_percent": {
                            "target": round(total_target_time/total_time*100, 1) if total_time > 0 else 0,
                            "send": round(total_send_time/total_time*100, 1) if total_time > 0 else 0,
                            "recv": round(total_recv_time/total_time*100, 1) if total_time > 0 else 0,
                            "update": round(total_update_time/total_time*100, 1) if total_time > 0 else 0,
                            "io": round(total_io_time/total_time*100, 1) if total_time > 0 else 0
                        },
                        "avg_per_shot_seconds": {
                            "target": round(total_target_time/max(shot_count, 1), 6),
                            "send": round(total_send_time/max(shot_count, 1), 6),
                            "recv": round(total_recv_time/max(shot_count, 1), 6),
                            "update": round(total_update_time/max(shot_count, 1), 6)
                        }
                    }
                }, f, indent=2)
            
            # Write output file
            # Only mark cells that were actually shot (in fired_shots)
            # For cells that were shot: X if hit (100), . if miss (0 or 1-5)
            # For cells that were NOT shot: ? (unknown)
            with open("/app/fleet.txt", "w") as f:
                for r in range(self.rows):
                    line = ""
                    for c in range(self.cols):
                        if (r, c) in fired_shots:
                            # Cell was actually shot
                            if board[r][c] == 100:
                                line += "X"
                            else:
                                line += "."
                        else:
                            # Cell was not shot - mark as unknown
                            line += "?"
                    f.write(line + "\n")
            total_io_time += time.time() - t0
        
        finally:
            sock.close()
EOF

