#!/usr/bin/env python3
"""
Generate test cases for verification.
These are random initial configurations that the agent's predictor must handle correctly.
"""

import json
import random
import os

# Use the same CA logic as the simulator
GRID_SIZE = 20
STATES = 3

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

def step_grid(grid):
    new_grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            new_grid[y][x] = apply_rule(grid, x, y)
    return new_grid

def generate_random_grid(density=0.3, seed=None):
    if seed is not None:
        random.seed(seed)
    grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if random.random() < density:
                grid[y][x] = random.choice([1, 1, 1, 2])  # Bias toward alive
    return grid

def main():
    os.makedirs('/app/test_cases', exist_ok=True)
    
    # Generate test cases with various K values
    test_configs = [
        {'seed': 42, 'density': 0.25, 'k': 5},
        {'seed': 123, 'density': 0.30, 'k': 10},
        {'seed': 456, 'density': 0.20, 'k': 3},
        {'seed': 789, 'density': 0.35, 'k': 7},
        {'seed': 1011, 'density': 0.28, 'k': 15},
    ]
    
    for i, config in enumerate(test_configs):
        initial = generate_random_grid(config['density'], config['seed'])
        
        # Simulate K steps to get expected output
        grid = [row[:] for row in initial]
        for _ in range(config['k']):
            grid = step_grid(grid)
        
        test_case = {
            'id': i,
            'initial': initial,
            'k': config['k']
            # 'expected' removed to prevent leaking answer to agent
        }
        
        with open(f'/app/test_cases/case_{i}.json', 'w') as f:
            json.dump(test_case, f)
    
    # Also save metadata
    with open('/app/test_cases/metadata.json', 'w') as f:
        json.dump({
            'num_cases': len(test_configs),
            'grid_size': GRID_SIZE,
            'states': STATES
        }, f)

if __name__ == '__main__':
    main()
