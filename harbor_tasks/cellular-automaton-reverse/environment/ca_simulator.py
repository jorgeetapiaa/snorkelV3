#!/usr/bin/env python3
"""
Cellular Automaton Simulator with CLI Interface

A black-box 2D cellular automaton that agents must probe to infer its update rule.
The rule is deliberately complex and not documented - agents must discover it
through systematic experimentation.
"""


import json
import hashlib
from typing import Optional

# Grid configuration
GRID_SIZE = 20
STATES = 3  # 0=dead, 1=alive, 2=dying

# Step budget - this is the key constraint that makes the task challenging
MAX_STEPS = 300


class CellularAutomaton:
    """2D cellular automaton with toroidal boundary conditions."""
    
    def __init__(self):
        self.grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.step_count = 0
        self.total_steps_used = 0
        self.snapshots = {}
    
    def reset(self):
        """Clear the grid to all dead cells."""
        self.grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.step_count = 0
    
    def seed(self, cells: list[tuple[int, int, int]]):
        """
        Seed the grid with initial cell states.
        Each tuple is (x, y, state) where state is 0, 1, or 2.
        """
        self.reset()
        for x, y, state in cells:
            if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE and 0 <= state < STATES:
                self.grid[y][x] = state
    
    def _count_neighbors_radius(self, x: int, y: int, radius: int, target_state: int) -> int:
        """Count neighbors of a specific state within given radius (toroidal)."""
        count = 0
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx == 0 and dy == 0:
                    continue
                nx = (x + dx) % GRID_SIZE
                ny = (y + dy) % GRID_SIZE
                if self.grid[ny][nx] == target_state:
                    count += 1
        return count
    
    def _apply_rule(self, x: int, y: int) -> int:
        """
        Apply the secret update rule to determine next state.
        
        THE RULE (agents must discover this through experimentation):
        - Uses radius-2 neighborhood for counting LIVE cells (state 1)
        - Uses radius-1 neighborhood for counting DYING cells (state 2)
        - Uniform across grid (no position-dependency)
        
        - Birth: dead->alive if live_r2 in [5,6,7] AND dying_r1 < 2
        - Survival: alive stays alive if live_r2 in [4,5,6,7,8,9]
        - Death: alive->dying otherwise
        - Decay: dying->dead always
        """
        current = self.grid[y][x]
        
        # Count live neighbors in radius 2
        live_r2 = self._count_neighbors_radius(x, y, 2, 1)
        # Count dying neighbors in radius 1
        dying_r1 = self._count_neighbors_radius(x, y, 1, 2)
        
        if current == 0:  # Dead
            # Birth: need 5-7 live neighbors (r2), and few dying nearby
            if 5 <= live_r2 <= 7 and dying_r1 < 2:
                return 1
            return 0
        elif current == 1:  # Alive
            # Survival: need 4-9 live neighbors (r2)
            if 4 <= live_r2 <= 9:
                return 1
            return 2  # Become dying
        else:  # Dying (state 2)
            return 0  # Always decay to dead
    
    def step(self, n: int = 1) -> bool:
        """
        Advance simulation by n steps.
        Returns False if budget exceeded.
        """
        if self.total_steps_used + n > MAX_STEPS:
            return False
        
        for _ in range(n):
            new_grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
            for y in range(GRID_SIZE):
                for x in range(GRID_SIZE):
                    new_grid[y][x] = self._apply_rule(x, y)
            self.grid = new_grid
            self.step_count += 1
            self.total_steps_used += 1
        
        return True
    
    def snapshot(self, name: str):
        """Save current grid state with a name."""
        self.snapshots[name] = {
            'grid': [row[:] for row in self.grid],
            'step': self.step_count
        }
    
    def get_snapshot(self, name: str) -> Optional[dict]:
        """Retrieve a saved snapshot."""
        return self.snapshots.get(name)
    
    def display(self) -> str:
        """Return string representation of current grid."""
        chars = {0: '.', 1: '#', 2: 'x'}
        lines = []
        lines.append(f"Step: {self.step_count} | Budget remaining: {MAX_STEPS - self.total_steps_used}")
        lines.append("   " + "".join(f"{i%10}" for i in range(GRID_SIZE)))
        lines.append("   " + "-" * GRID_SIZE)
        for y, row in enumerate(self.grid):
            line = f"{y:2d}|" + "".join(chars[c] for c in row)
            lines.append(line)
        return "\n".join(lines)
    
    def to_json(self) -> str:
        """Export current state as JSON."""
        return json.dumps({
            'grid': self.grid,
            'step': self.step_count,
            'budget_remaining': MAX_STEPS - self.total_steps_used
        })
    
    def grid_hash(self) -> str:
        """Return hash of current grid state for verification."""
        flat = str(self.grid)
        return hashlib.sha256(flat.encode()).hexdigest()[:16]


def parse_cells(cell_str: str) -> list[tuple[int, int, int]]:
    """Parse cell specification: x1,y1,s1;x2,y2,s2;..."""
    cells = []
    if not cell_str.strip():
        return cells
    for part in cell_str.split(';'):
        coords = part.strip().split(',')
        if len(coords) == 3:
            x, y, s = int(coords[0]), int(coords[1]), int(coords[2])
            cells.append((x, y, s))
        elif len(coords) == 2:
            # Default to state 1 (alive) if state not specified
            x, y = int(coords[0]), int(coords[1])
            cells.append((x, y, 1))
    return cells


def main():
    ca = CellularAutomaton()
    print("Cellular Automaton Simulator v1.0")
    print(f"Grid: {GRID_SIZE}x{GRID_SIZE} | States: 0=dead(.), 1=alive(#), 2=dying(x)")
    print(f"Step budget: {MAX_STEPS}")
    print("Commands: seed <cells>, step [n], show, snapshot <name>, json, hash, budget, help, quit")
    print()
    
    while True:
        try:
            line = input("ca> ").strip()
        except EOFError:
            break
        
        if not line:
            continue
        
        parts = line.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""
        
        if cmd == "quit" or cmd == "exit":
            break
        
        elif cmd == "help":
            print("""Commands:
  seed <cells>     - Reset grid and place cells. Format: x1,y1,s1;x2,y2,s2;...
                     State is optional (defaults to 1). Example: seed 5,5;6,5;7,5
  step [n]         - Advance simulation by n steps (default 1). Uses step budget.
  show             - Display current grid state.
  snapshot <name>  - Save current state with given name.
  recall <name>    - Display a saved snapshot.
  json             - Output current state as JSON.
  hash             - Output hash of current grid (for verification).
  budget           - Show remaining step budget.
  help             - Show this help.
  quit             - Exit simulator.""")
        
        elif cmd == "seed":
            try:
                cells = parse_cells(arg)
                ca.seed(cells)
                print(f"Seeded {len(cells)} cells. Grid reset to step 0.")
                print(ca.display())
            except Exception as e:
                print(f"Error parsing cells: {e}")
        
        elif cmd == "step":
            try:
                n = int(arg) if arg else 1
                if n < 1:
                    print("Step count must be positive.")
                elif ca.step(n):
                    print(ca.display())
                else:
                    remaining = MAX_STEPS - ca.total_steps_used
                    print(f"ERROR: Insufficient budget. Remaining: {remaining}, Requested: {n}")
            except ValueError:
                print("Invalid step count. Use: step [n]")
        
        elif cmd == "show":
            print(ca.display())
        
        elif cmd == "snapshot":
            if not arg:
                print("Usage: snapshot <name>")
            else:
                ca.snapshot(arg)
                print(f"Snapshot '{arg}' saved at step {ca.step_count}.")
        
        elif cmd == "recall":
            if not arg:
                print("Usage: recall <name>")
            else:
                snap = ca.get_snapshot(arg)
                if snap:
                    print(f"Snapshot '{arg}' (step {snap['step']}):")
                    chars = {0: '.', 1: '#', 2: 'x'}
                    print("   " + "".join(f"{i%10}" for i in range(GRID_SIZE)))
                    print("   " + "-" * GRID_SIZE)
                    for y, row in enumerate(snap['grid']):
                        print(f"{y:2d}|" + "".join(chars[c] for c in row))
                else:
                    print(f"Snapshot '{arg}' not found.")
        
        elif cmd == "json":
            print(ca.to_json())
        
        elif cmd == "hash":
            print(f"Grid hash: {ca.grid_hash()}")
        
        elif cmd == "budget":
            remaining = MAX_STEPS - ca.total_steps_used
            print(f"Steps used: {ca.total_steps_used}/{MAX_STEPS} | Remaining: {remaining}")
        
        else:
            print(f"Unknown command: {cmd}. Type 'help' for available commands.")
    
    print("Goodbye.")


if __name__ == "__main__":
    main()
