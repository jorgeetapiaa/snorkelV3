#!/bin/bash

# Information for the Oracle Agent
# This script demonstrates the "correct" solution.
# In a real run, the agent would need to discover this rule.
# For the oracle, we simply write the correct predictor and answer.

cat > /app/predictor.py << 'EOF'
"""
Predictor for the unknown Cellular Automaton.
Inferred Rule:
- 3 states: 0, 1, 2
- Neighborhood:
    - Life neighbors (state 1) counted in radius 2 (Moore)
    - Dying neighbors (state 2) counted in radius 1 (Moore)
- Transitions:
    - 0 -> 1 if live_r2 in [5,6,7] and dying_r1 < 2
    - 1 -> 1 if live_r2 in [4,5,6,7,8,9]
    - 1 -> 2 otherwise
    - 2 -> 0 always
"""

GRID_SIZE = 20

def count_neighbors_radius(grid, x, y, radius, target_state):
    count = 0
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx == 0 and dy == 0:
                continue
            nx = (x + dx) % GRID_SIZE
            ny = (y + dy) % GRID_SIZE
            if grid[ny][nx] == target_state:
                count += 1
    return count

def apply_rule(grid, x, y):
    current = grid[y][x]
    live_r2 = count_neighbors_radius(grid, x, y, 2, 1)
    dying_r1 = count_neighbors_radius(grid, x, y, 1, 2)
    
    if current == 0:
        if 5 <= live_r2 <= 7 and dying_r1 < 2:
            return 1
        return 0
    elif current == 1:
        if 4 <= live_r2 <= 9:
            return 1
        return 2
    else:
        return 0

def predict(initial_grid: list[list[int]], k: int) -> list[list[int]]:
    current_grid = [row[:] for row in initial_grid]
    
    for _ in range(k):
        next_grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                next_grid[y][x] = apply_rule(current_grid, x, y)
        current_grid = next_grid
            
    return current_grid
EOF

# Now generate the answer.txt for the provided test case
python3 -c "
import json
import sys
sys.path.append('/app')
from predictor import predict

with open('/app/test_cases/case_0.json', 'r') as f:
    data = json.load(f)

initial = data['initial']
k = data['k']
result = predict(initial, k)

with open('/app/answer.txt', 'w') as f:
    for row in result:
        print(' '.join(map(str, row)), file=f)
"
