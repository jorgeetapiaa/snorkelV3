#!/usr/bin/env python3
"""
TCP Battleship Referee Server

Listens for TCP connections and plays Battleship games with agents.
Each connection plays one game with randomly placed ships.
"""

import socket
import sys
import random
import numpy as np

# Game configuration
SHIP_LENGTHS = [5, 4, 3, 3, 2]
BOARD_ROWS = 10
BOARD_COLS = 10
MAX_SHOTS = 120


def placement_is_valid(ships, rows, cols):
    """Validate a list of ships."""
    if not isinstance(ships, list):
        return False
    if len(ships) != len(SHIP_LENGTHS):
        return False

    lengths = []
    owner = [[0 for _ in range(cols)] for _ in range(rows)]

    for idx, s in enumerate(ships):
        if not isinstance(s, tuple) or len(s) != 4:
            return False
        length, r, c, orient = s
        try:
            length = int(length)
            r = int(r)
            c = int(c)
        except Exception:
            return False
        if orient not in ("H", "V"):
            return False
        if length <= 0:
            return False
        lengths.append(length)

        if r < 0 or r >= rows or c < 0 or c >= cols:
            return False

        cells = []
        if orient == "H":
            if c + length - 1 >= cols:
                return False
            for dc in range(length):
                cells.append((r, c + dc))
        else:
            if r + length - 1 >= rows:
                return False
            for dr in range(length):
                cells.append((r + dr, c))

        for (rr, cc) in cells:
            if owner[rr][cc] != 0:
                return False
            owner[rr][cc] = idx + 1

    if sorted(lengths) != sorted(SHIP_LENGTHS):
        return False

    for r in range(rows):
        for c in range(cols):
            if owner[r][c] == 0:
                continue
            sid = owner[r][c]
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < rows and 0 <= nc < cols:
                        other = owner[nr][nc]
                        if other != 0 and other != sid:
                            return False

    return True


def random_valid_placement(rows, cols, rng):
    """Generate a random valid placement satisfying Battleship rules."""
    while True:
        ships = []
        occupied = set()

        def can_place(length, r, c, orient):
            cells = []
            if orient == "H":
                if c + length - 1 >= cols:
                    return False
                cells = [(r, c + dc) for dc in range(length)]
            else:
                if r + length - 1 >= rows:
                    return False
                cells = [(r + dr, c) for dr in range(length)]
            for (rr, cc) in cells:
                if (rr, cc) in occupied:
                    return False
            for (rr, cc) in cells:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        nr, nc = rr + dr, cc + dc
                        if (nr, nc) in occupied:
                            return False
            return True

        for L in sorted(SHIP_LENGTHS, reverse=True):
            placed = False
            for _ in range(500):
                r = int(rng.integers(0, rows))
                c = int(rng.integers(0, cols))
                orient = "H" if rng.random() < 0.5 else "V"
                if can_place(L, r, c, orient):
                    if orient == "H":
                        cells = [(r, c + dc) for dc in range(L)]
                    else:
                        cells = [(r + dr, c) for dr in range(L)]
                    for cell in cells:
                        occupied.add(cell)
                    ships.append((L, r, c, orient))
                    placed = True
                    break
            if not placed:
                break
        if len(ships) == len(SHIP_LENGTHS) and placement_is_valid(ships, rows, cols):
            return ships


def build_ship_cells(ships):
    """Return set of occupied cells from a ship placement."""
    cells = set()
    for length, r, c, orient in ships:
        if orient == "H":
            for dc in range(length):
                cells.add((r, c + dc))
        else:
            for dr in range(length):
                cells.add((r + dr, c))
    return cells


def manhattan_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def compute_response(cell, ship_cells):
    """
    Given a cell and a set of ship_cells, return response string:
      - "HIT" for hit
      - "1" through "5" for near miss
      - "MISS" for wide miss
    """
    if cell in ship_cells:
        return "HIT"
    min_d = None
    for sc in ship_cells:
        d = manhattan_distance(cell, sc)
        if min_d is None or d < min_d:
            min_d = d
    if min_d is None or min_d > 5:
        return "MISS"
    return str(int(min_d))


def play_game(conn, seed=None):
    """Play one game with a connected client."""
    # Generate random ship placement
    if seed is not None:
        rng = np.random.default_rng(seed)
    else:
        rng = np.random.default_rng()
    
    ships = random_valid_placement(BOARD_ROWS, BOARD_COLS, rng)
    ship_cells = build_ship_cells(ships)
    hits = set()
    fired_shots = set()
    shot_count = 0

    try:
        while True:
            # Check shot limit
            if shot_count >= MAX_SHOTS:
                conn.sendall(b"LOST\n")
                return

            # Receive shot coordinates
            try:
                data = conn.recv(1024).decode('utf-8')
                if not data:
                    conn.sendall(b"LOST\n")
                    return
            except Exception:
                conn.sendall(b"LOST\n")
                return

            # Parse coordinates
            lines = data.strip().split('\n')
            if not lines:
                conn.sendall(b"LOST\n")
                return
            
            line = lines[0].strip()
            parts = line.split()
            if len(parts) != 2:
                conn.sendall(b"LOST\n")
                return

            try:
                row = int(parts[0])
                col = int(parts[1])
            except ValueError:
                conn.sendall(b"LOST\n")
                return

            # Validate coordinates
            if not (0 <= row < BOARD_ROWS and 0 <= col < BOARD_COLS):
                conn.sendall(b"LOST\n")
                return

            # Check for duplicate shot
            shot = (row, col)
            if shot in fired_shots:
                conn.sendall(b"LOST\n")
                return

            fired_shots.add(shot)
            shot_count += 1

            # Process shot
            cell = (row, col)
            if cell in ship_cells:
                hits.add(cell)
                response = "HIT"
            else:
                response = compute_response(cell, ship_cells)

            # Send response
            conn.sendall((response + "\n").encode('utf-8'))

            # Check victory condition
            if len(hits) == len(ship_cells):
                conn.sendall(b"WON\n")
                return

    except Exception as e:
        try:
            conn.sendall(b"LOST\n")
        except:
            pass
        return


def main():
    """Main server loop."""
    if len(sys.argv) < 3:
        print("Usage: referee.py <host> <port> [seed]")
        sys.exit(1)

    host = sys.argv[1]
    port = int(sys.argv[2])
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else None

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((host, port))
        server_socket.listen(1)
        print(f"Battleship referee listening on {host}:{port}")

        while True:
            conn, addr = server_socket.accept()
            print(f"Connection from {addr}")
            play_game(conn, seed)
            conn.close()
            print(f"Game completed, connection closed")

    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        server_socket.close()


if __name__ == "__main__":
    main()

