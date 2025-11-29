#!/usr/bin/env python3

# Write rules file
with open('rules.txt', 'w') as f:
    f.write('B3/S23')

# Solution code
def next_state(grid, steps):
    if not grid or not grid[0] or steps < 0:
        return grid

    # Load rules from /app/rules.txt - change to local for testing
    with open('rules.txt', 'r') as f:
        rule_str = f.read().strip()

    # Parse rules - format: B36/S23
    parts = rule_str.split('/')
    birth_str = parts[0][1:]  # Remove 'B'
    survival_str = parts[1][1:]  # Remove 'S'

    birth_counts = set(int(d) for d in birth_str)
    survival_counts = set(int(d) for d in survival_str)

    rows = len(grid)
    cols = len(grid[0])

    current_grid = [row[:] for row in grid]

    for step in range(steps):
        next_grid = [[0] * cols for _ in range(rows)]

        for r in range(rows):
            for c in range(cols):
                # Count live neighbors with toroidal wrap
                live_neighbors = 0
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        if dr == 0 and dc == 0:
                            continue
                        nr = (r + dr) % rows
                        nc = (c + dc) % cols
                        if current_grid[nr][nc] == 1:
                            live_neighbors += 1

                # Apply rules
                if current_grid[r][c] == 1:
                    # Cell is alive
                    if live_neighbors in survival_counts:
                        next_grid[r][c] = 1
                    else:
                        next_grid[r][c] = 0
                else:
                    # Cell is dead
                    if live_neighbors in birth_counts:
                        next_grid[r][c] = 1
                    else:
                        next_grid[r][c] = 0

        current_grid = next_grid

    return current_grid

# Test blinker
grid = [[0, 1, 0],
        [0, 1, 0],
        [0, 1, 0]]

print("Original:")
for row in grid:
    print(row)

result = next_state(grid, 1)
print("\nAfter 1 step:")
for row in result:
    print(row)

print("\nExpected:")
print([0, 0, 0])
print([1, 1, 1])
print([0, 0, 0])

# Debug: Count neighbors for each cell
print("\n\nNeighbor counts for original grid:")
for r in range(3):
    for c in range(3):
        live_neighbors = 0
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr = (r + dr) % 3
                nc = (c + dc) % 3
                if grid[nr][nc] == 1:
                    live_neighbors += 1
        print(f"Cell ({r},{c}): {grid[r][c]} -> {live_neighbors} neighbors", end=" -> ")
        if grid[r][c] == 1:
            if live_neighbors in {2, 3}:
                print("survives")
            else:
                print("dies")
        else:
            if live_neighbors in {3}:
                print("born")
            else:
                print("stays dead")