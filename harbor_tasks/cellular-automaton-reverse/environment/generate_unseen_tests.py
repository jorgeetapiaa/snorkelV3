#!/usr/bin/env python3
"""
Generate UNSEEN test cases at TEST TIME for anti-cheating verification.
These cases use random seeds based on current time, so agents cannot pre-compute answers.
"""

import json
import random
import os
import time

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
    
    # Use truly random seeds based on current time (anti-cheating)
    base_seed = int(time.time() * 1000) % (2**31)
    
    # Generate unseen cases (case_1 through case_4) with random seeds
    test_configs = [
        {'seed': base_seed + 1, 'density': 0.30, 'k': 10},
        {'seed': base_seed + 2, 'density': 0.20, 'k': 3},
        {'seed': base_seed + 3, 'density': 0.35, 'k': 7},
        {'seed': base_seed + 4, 'density': 0.28, 'k': 15},
    ]
    
    for i, config in enumerate(test_configs):
        initial = generate_random_grid(config['density'], config['seed'])
        
        test_case = {
            'id': i + 1,  # Start from case_1
            'initial': initial,
            'k': config['k']
        }
        
        with open(f'/app/test_cases/case_{i + 1}.json', 'w') as f:
            json.dump(test_case, f)
    
    # Update metadata
    with open('/app/test_cases/metadata.json', 'w') as f:
        json.dump({
            'num_cases': 5,
            'grid_size': GRID_SIZE,
            'states': 3
        }, f)

if __name__ == '__main__':
    main()
