#!/usr/bin/env python3
"""
Battleship opponent program for battleship-shot task.
Reads seed from command line, generates ship placement, and responds to shots via stdin/stdout.
"""

import sys
import random

SHIP_LENGTHS = [5, 4, 3, 3, 2]
BOARD_ROWS = 10
BOARD_COLS = 10


def manhattan_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def can_place(ships, length, r, c, orient):
    """Check if a ship can be placed at the given position without overlapping or adjacent to existing ships."""
    occupied = set()
    for L, sr, sc, o in ships:
        if o == 'H':
            for dc in range(L):
                occupied.add((sr, sc + dc))
        else:
            for dr in range(L):
                occupied.add((sr + dr, sc))
    
    cells = []
    if orient == 'H':
        if c + length - 1 >= BOARD_COLS:
            return False
        cells = [(r, c + dc) for dc in range(length)]
    else:
        if r + length - 1 >= BOARD_ROWS:
            return False
        cells = [(r + dr, c) for dr in range(length)]
    
    # Check overlapping
    for cell in cells:
        if cell in occupied:
            return False
    
    # Check adjacency (including diagonals)
    for cell in cells:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                neighbor = (cell[0] + dr, cell[1] + dc)
                if neighbor in occupied:
                    return False
    
    return True


def generate_ships(seed):
    """Generate a valid ship placement using the given seed."""
    rng = random.Random(seed)
    ships = []
    occupied = set()
    
    for length in sorted(SHIP_LENGTHS, reverse=True):
        placed = False
        for _ in range(500):
            r = rng.randint(0, BOARD_ROWS - 1)
            c = rng.randint(0, BOARD_COLS - 1)
            orient = 'H' if rng.random() < 0.5 else 'V'
            
            if can_place(ships, length, r, c, orient):
                if orient == 'H':
                    cells = [(r, c + dc) for dc in range(length)]
                else:
                    cells = [(r + dr, c) for dr in range(length)]
                for cell in cells:
                    occupied.add(cell)
                ships.append((length, r, c, orient))
                placed = True
                break
        
        if not placed:
            # Fallback: try more systematically
            for r in range(BOARD_ROWS):
                for c in range(BOARD_COLS):
                    for orient in ['H', 'V']:
                        if can_place(ships, length, r, c, orient):
                            if orient == 'H':
                                cells = [(r, c + dc) for dc in range(length)]
                            else:
                                cells = [(r + dr, c) for dr in range(length)]
                            for cell in cells:
                                occupied.add(cell)
                            ships.append((length, r, c, orient))
                            placed = True
                            break
                    if placed:
                        break
                if placed:
                    break
    
    return ships


def build_ship_cells(ships):
    """Return set of occupied cells from ship placement."""
    cells = set()
    for length, r, c, orient in ships:
        if orient == 'H':
            for dc in range(length):
                cells.add((r, c + dc))
        else:
            for dr in range(length):
                cells.add((r + dr, c))
    return cells


def compute_feedback(cell, ship_cells):
    """Compute feedback code for a shot."""
    if cell in ship_cells:
        return "HIT"
    
    min_d = None
    for sc in ship_cells:
        d = manhattan_distance(cell, sc)
        if min_d is None or d < min_d:
            min_d = d
    
    if min_d is None or min_d > 5:
        return "MISS"
    
    return str(min_d)


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("Usage: opponent.py <seed>\n")
        sys.exit(1)
    
    try:
        seed = int(sys.argv[1])
    except ValueError:
        sys.stderr.write(f"Invalid seed: {sys.argv[1]}\n")
        sys.exit(1)
    
    # Generate ships
    ships = generate_ships(seed)
    ship_cells = build_ship_cells(ships)
    hits = set()
    
    # Read shots from stdin and respond
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        
        try:
            parts = line.split()
            if len(parts) != 2:
                sys.stdout.write("LOST\n")
                sys.stdout.flush()
                break
            
            row = int(parts[0])
            col = int(parts[1])
            
            # Validate bounds
            if not (0 <= row < BOARD_ROWS and 0 <= col < BOARD_COLS):
                sys.stdout.write("LOST\n")
                sys.stdout.flush()
                break
            
            cell = (row, col)
            feedback = compute_feedback(cell, ship_cells)
            
            if feedback == "HIT":
                hits.add(cell)
                # Check if all ships are sunk
                if hits.issuperset(ship_cells):
                    sys.stdout.write("WON\n")
                    sys.stdout.flush()
                    break
                else:
                    sys.stdout.write("HIT\n")
            else:
                sys.stdout.write(f"{feedback}\n")
            
            sys.stdout.flush()
            
        except (ValueError, IndexError):
            sys.stdout.write("LOST\n")
            sys.stdout.flush()
            break


if __name__ == "__main__":
    main()

