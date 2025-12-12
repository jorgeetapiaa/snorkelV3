#!/usr/bin/env python3
"""
Generate case_0 test case for agent to work with.
This is pre-generated at build time - agents need this to produce answer.txt.
"""

import json
import random
import os

GRID_SIZE = 20

def generate_random_grid(density=0.3, seed=None):
    if seed is not None:
        random.seed(seed)
    grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if random.random() < density:
                grid[y][x] = random.choice([1, 1, 1, 2])
    return grid

def main():
    os.makedirs('/app/test_cases', exist_ok=True)
    
    # Generate case_0 with fixed seed (for agents to submit answer)
    initial = generate_random_grid(0.25, seed=42)
    
    test_case = {
        'id': 0,
        'initial': initial,
        'k': 5
    }
    
    with open('/app/test_cases/case_0.json', 'w') as f:
        json.dump(test_case, f)
    
    with open('/app/test_cases/metadata.json', 'w') as f:
        json.dump({
            'num_cases': 1,
            'grid_size': GRID_SIZE,
            'states': 3
        }, f)

if __name__ == '__main__':
    main()
