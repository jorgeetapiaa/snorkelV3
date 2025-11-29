#!/usr/bin/env python3
"""Interactive test runner for cellular automaton simulator.
TERMINUS-CANARY-b8f9c2a1-5d4e-7b3f-9a8c-2e1d4f6c8a9b
"""

import time
import os
import sys
import importlib.util
import traceback

def load_solution():
    """Dynamically load the solution module"""
    try:
        spec = importlib.util.spec_from_file_location("solution", "/app/solution.py")
        if spec and spec.loader:
            solution = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(solution)
            return solution
    except Exception as e:
        print(f"Error loading solution: {e}")
        return None

def run_tests():
    """Run test cases and report results"""
    solution = load_solution()
    if not solution:
        print("Failed to load solution.py")
        return False

    if not hasattr(solution, 'next_state'):
        print("ERROR: next_state function not found in solution.py")
        return False

    test_cases = [
        {
            "name": "Test 1: Single step blinker (Game of Life)",
            "rules": "B3/S23",
            "grid": [[0, 1, 0], [0, 1, 0], [0, 1, 0]],
            "steps": 1,
            "expected": [[0, 0, 0], [1, 1, 1], [0, 0, 0]]
        },
        {
            "name": "Test 2: Two steps blinker (Game of Life)",
            "rules": "B3/S23",
            "grid": [[0, 1, 0], [0, 1, 0], [0, 1, 0]],
            "steps": 2,
            "expected": [[0, 1, 0], [0, 1, 0], [0, 1, 0]]
        },
        {
            "name": "Test 3: Toroidal wrap test",
            "rules": "B3/S23",
            "grid": [[1, 1, 0], [1, 1, 0], [0, 0, 0]],
            "steps": 1,
            "expected": [[1, 1, 0], [1, 1, 0], [0, 0, 0]]
        },
        {
            "name": "Test 4: Custom rule B36/S23",
            "rules": "B36/S23",
            "grid": [[0, 0, 0], [1, 1, 1], [0, 0, 0]],
            "steps": 1,
            "expected": [[0, 1, 0], [0, 1, 0], [0, 1, 0]]
        },
        {
            "name": "Test 5: Empty grid",
            "rules": "B3/S23",
            "grid": [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
            "steps": 5,
            "expected": [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        }
    ]

    passed = 0
    for i, test in enumerate(test_cases):
        # Write rules file
        with open('/app/rules.txt', 'w') as f:
            f.write(test['rules'])

        try:
            result = solution.next_state(test['grid'], test['steps'])
            if result == test['expected']:
                passed += 1
                print(f"✓ {test['name']}: PASSED")
            else:
                print(f"\n✗ {test['name']}: FAILED")
                print(f"  Input grid: {test['grid']}")
                print(f"  Steps: {test['steps']}")
                print(f"  Rules: {test['rules']}")
                print(f"  Expected: {test['expected']}")
                print(f"  Got: {result}")
                print("\nFirst failing test found. Fix this and save to re-run.\n")
                return False
        except Exception as e:
            print(f"\n✗ {test['name']}: ERROR")
            print(f"  Exception: {e}")
            traceback.print_exc()
            return False

    print(f"\n🎉 All {passed}/{len(test_cases)} tests passed!")
    return True

def main():
    print("=" * 60)
    print("CELLULAR AUTOMATON SIMULATOR - Interactive Test Runner")
    print("=" * 60)
    print("\nWatching /app/solution.py for changes...")
    print("Save your solution to /app/solution.py to run tests.\n")

    last_mtime = 0
    while True:
        try:
            current_mtime = os.path.getmtime('/app/solution.py')
            if current_mtime > last_mtime:
                last_mtime = current_mtime
                print("\n" + "=" * 60)
                print("Running tests...")
                print("=" * 60)
                if run_tests():
                    print("\nSolution complete! Writing final version to /app/solution.py")
                    break
                else:
                    print("\nWaiting for changes to /app/solution.py...")
        except FileNotFoundError:
            pass
        except KeyboardInterrupt:
            print("\nExiting...")
            sys.exit(0)
        time.sleep(1)

if __name__ == "__main__":
    main()