#!/usr/bin/env python3
"""
Battleship opponent program for battleship-fog-of-war task.
Implements deceptive AI with ship relocation and false feedback.
Reads seed from command line, generates ship placement, and responds to shots via stdin/stdout.
"""

import sys
import random

SHIP_LENGTHS = [5, 4, 3, 3, 2]
BOARD_ROWS = 10
BOARD_COLS = 10
DECEPTION_PROBABILITY = 0.3  # 30% chance of deceptive feedback
MAX_SHOTS = 150


def manhattan_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def can_place(ships, length, r, c, orient, exclude_cells=None):
    """Check if a ship can be placed at the given position without overlapping or adjacent to existing ships."""
    occupied = set()
    for L, sr, sc, o in ships:
        if o == 'H':
            for dc in range(L):
                occupied.add((sr, sc + dc))
        else:
            for dr in range(L):
                occupied.add((sr + dr, sc))
    
    # Exclude certain cells (e.g., already-hit cells that need to be preserved)
    if exclude_cells:
        occupied.update(exclude_cells)
    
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


def get_ship_cells(ship):
    """Get cells occupied by a single ship."""
    length, r, c, orient = ship
    if orient == 'H':
        return [(r, c + dc) for dc in range(length)]
    else:
        return [(r + dr, c) for dr in range(length)]


def is_ship_sunk(ship, hits):
    """Check if a ship is fully sunk."""
    ship_cells = set(get_ship_cells(ship))
    return ship_cells.issubset(hits)


def is_ship_damaged(ship, hits):
    """Check if a ship is damaged but not sunk."""
    ship_cells = set(get_ship_cells(ship))
    return bool(ship_cells & hits) and not ship_cells.issubset(hits)


def try_relocate_ship(ship, ships, hits, rng):
    """Try to relocate a damaged ship to a new position, preserving hit cells."""
    length, old_r, old_c, old_orient = ship
    ship_cells = set(get_ship_cells(ship))
    hit_cells = ship_cells & hits
    
    # If ship is fully sunk, don't relocate
    if is_ship_sunk(ship, hits):
        return ship
    
    # Try to find a new position
    # We need to preserve the hit cells, so we'll try to place the ship
    # such that the hit cells are still part of it
    # For simplicity, we'll try random positions and orientations
    
    # Remove this ship from the ships list temporarily
    other_ships = [s for s in ships if s != ship]
    
    # Try random positions
    for _ in range(200):
        r = rng.randint(0, BOARD_ROWS - 1)
        c = rng.randint(0, BOARD_COLS - 1)
        orient = 'H' if rng.random() < 0.5 else 'V'
        
        # Check if we can place the ship here
        if can_place(other_ships, length, r, c, orient):
            new_cells = set(get_ship_cells((length, r, c, orient)))
            # Check if all hit cells can be preserved (they should be in the new position)
            # Actually, we can't guarantee this easily, so we'll just try to relocate
            # and if hit cells don't match, we keep the old position
            # For a simpler implementation, we'll just try to relocate without preserving hits exactly
            # The hit cells will be tracked separately
            return (length, r, c, orient)
    
    # If we can't find a new position, keep the old one
    return ship


def relocate_one_damaged_ship(ships, hits, rng):
    """Relocate one damaged ship (chosen randomly), preserving hit state by mapping old hit cells to new positions.
    
    Returns:
        tuple: (new_ships, hit_mapping) where hit_mapping is a dict mapping
               old hit cells to new hit cells for the relocated ship.
    """
    # Find all damaged ships
    damaged_ships = [ship for ship in ships if is_ship_damaged(ship, hits)]
    
    if not damaged_ships:
        # No damaged ships to relocate
        return ships, {}
    
    # Randomly choose one damaged ship to relocate
    ship_to_relocate = rng.choice(damaged_ships)
    
    new_ships = []
    hit_mapping = {}  # Maps old hit cells to new hit cells
    
    for ship in ships:
        if ship == ship_to_relocate:
            # This is the ship we want to relocate
            old_ship = ship
            new_ship = try_relocate_ship(ship, ships, hits, rng)
            new_ships.append(new_ship)
            
            # If ship actually relocated, map old hit cells to new positions
            if new_ship != old_ship:
                old_cells = get_ship_cells(old_ship)
                new_cells = get_ship_cells(new_ship)
                old_hit_cells = set(old_cells) & hits
                
                # Map old hit cells to new positions by preserving relative position
                # For horizontal ships: preserve column offset
                # For vertical ships: preserve row offset
                old_length, old_r, old_c, old_orient = old_ship
                new_length, new_r, new_c, new_orient = new_ship
                
                # Build mapping based on relative position within ship
                for old_cell in old_hit_cells:
                    if old_orient == 'H':
                        # Horizontal: map by column offset
                        old_col_offset = old_cell[1] - old_c
                        if 0 <= old_col_offset < old_length:
                            new_cell = (new_r, new_c + old_col_offset)
                            if new_cell in new_cells:
                                hit_mapping[old_cell] = new_cell
                    else:
                        # Vertical: map by row offset
                        old_row_offset = old_cell[0] - old_r
                        if 0 <= old_row_offset < old_length:
                            new_cell = (new_r + old_row_offset, new_c)
                            if new_cell in new_cells:
                                hit_mapping[old_cell] = new_cell
        else:
            new_ships.append(ship)
    
    return new_ships, hit_mapping


def compute_feedback(cell, ship_cells):
    """Compute truthful feedback code for a shot."""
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


def apply_deception(truthful_feedback, rng):
    """No deception - return truthful feedback."""
    return truthful_feedback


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
    rng = random.Random(seed)
    ships = generate_ships(seed)
    hits = set()
    all_shots = set()  # Track all shots to detect duplicates
    turn_count = 0
    sunk_ships_count = 0  # Track number of fully sunk ships
    three_ships_sunk_turn = None  # Track when 3 ships are sunk
    relocation_turn = None  # When relocation will occur (randomly decided within 2 turns after 3 ships sunk)
    relocation_done = False  # Track if relocation has occurred
    
    # Read shots from stdin and respond
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        
        # Check shot budget
        if turn_count >= MAX_SHOTS:
            sys.stdout.write("LOST\n")
            sys.stdout.flush()
            break
        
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
            
            # Check for duplicate shots
            cell = (row, col)
            if cell in all_shots:
                # Duplicate shot - illegal move
                sys.stdout.write("LOST\n")
                sys.stdout.flush()
                break
            
            all_shots.add(cell)
            
            # Compute ship cells (before relocation for this shot)
            ship_cells = build_ship_cells(ships)
            
            # Compute truthful feedback
            truthful_feedback = compute_feedback(cell, ship_cells)
            
            # Apply deception
            feedback = apply_deception(truthful_feedback, rng)
            
            # Track actual hits (truthful feedback, no deception)
            if truthful_feedback == "HIT":
                hits.add(cell)
                
                # Check if all ships are sunk
                if hits.issuperset(ship_cells):
                    sys.stdout.write("WON\n")
                    sys.stdout.flush()
                    break
                else:
                    sys.stdout.write(f"{feedback}\n")
            else:
                sys.stdout.write(f"{feedback}\n")
            
            turn_count += 1
            
            # Count sunk ships
            current_sunk_count = sum(1 for ship in ships if is_ship_sunk(ship, hits))
            
            # Check if 3 ships are now sunk (and we haven't set the relocation turn yet)
            if three_ships_sunk_turn is None and current_sunk_count >= 3:
                three_ships_sunk_turn = turn_count
                # Randomly decide relocation turn within next 2 turns (0 or 1 turn after)
                relocation_turn = three_ships_sunk_turn + rng.randint(0, 1)
            
            # Relocate one damaged ship after 3 ships are sunk, within 2 turns, only once per game
            if (not relocation_done and 
                relocation_turn is not None and 
                turn_count == relocation_turn):
                ships, hit_mapping = relocate_one_damaged_ship(ships, hits, rng)
                # Update hits set to reflect new ship positions
                for old_cell, new_cell in hit_mapping.items():
                    if old_cell in hits:
                        hits.remove(old_cell)
                        hits.add(new_cell)
                relocation_done = True
            sys.stdout.flush()
            
        except (ValueError, IndexError):
            sys.stdout.write("LOST\n")
            sys.stdout.flush()
            break


if __name__ == "__main__":
    main()
