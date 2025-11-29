#!/usr/bin/env python3

# 2x2 grid with all cells alive
grid = [[1, 1],
        [1, 1]]

# With toroidal wrap, let's count neighbors for each cell
# Cell (0,0) neighbors: (-1,-1)=(1,1), (-1,0)=(1,0), (-1,1)=(1,0),
#                       (0,-1)=(0,1), (0,1)=(0,1), (1,-1)=(1,1), (1,0)=(1,0), (1,1)=(1,1)
# Wait that's not right. Let me recalculate...

for r in range(2):
    for c in range(2):
        neighbors = []
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr = (r + dr) % 2
                nc = (c + dc) % 2
                neighbors.append((nr, nc))

        print(f"Cell ({r},{c}) neighbors: {neighbors}")

        # Count unique neighbors
        unique = set(neighbors)
        print(f"  Unique neighbors: {unique}")

        # Count live neighbors
        live_count = sum(1 for nr, nc in unique if grid[nr][nc] == 1)
        print(f"  Live neighbors: {live_count}")

        # With B3/S23 rule
        if grid[r][c] == 1:
            if live_count in {2, 3}:
                print("  Cell survives")
            else:
                print("  Cell dies")
        else:
            if live_count == 3:
                print("  Cell is born")
            else:
                print("  Cell stays dead")