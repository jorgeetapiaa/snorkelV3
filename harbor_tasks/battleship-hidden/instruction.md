# Battleship Hidden: Probability-Based Targeting Agent

## Objective

Implement a Python agent capable of playing Battleship against randomly generated hidden ship configurations. Your agent must efficiently locate and sink all enemy vessels using a probability-based targeting strategy.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/hidden_battleship_agent.py` and define a class named `HiddenBattleshipAgent` with the following method:

**Method Signature:**
```python
def target(self, board) -> tuple[int, int]
```

### Method Specification

The `target` method accepts a single parameter:

- **`board`**: A two-dimensional list (list of lists) of integers representing the current game state. Each cell contains one of the following values:
  - `-1`: Cell has not been targeted yet (unknown)
  - `0`: Wide miss — no ship exists within 5 Manhattan distance units
  - `1` through `5`: Near miss — the closest ship cell is located exactly this many Manhattan distance units away (e.g., `3` means the nearest ship is 3 units distant)
  - `100`: Direct hit on a ship cell

The method must return a tuple `(row, col)` of zero-indexed coordinates indicating the next cell to target. Both coordinates must be valid integers within the board boundaries.

## Game Configuration

### Board Setup
- **Grid dimensions**: 10 rows × 10 columns (standard Battleship board)
- **Ship fleet**: Five vessels with the following lengths: 5, 4, 3, 3, and 2
- **Ship characteristics**:
  - Each ship occupies exactly one cell in width
  - Ships may be oriented either horizontally or vertically
  - Ships cannot overlap
  - Ships cannot be adjacent to each other (including diagonal adjacency)
- **Ship placement**: Generated randomly by the evaluation framework for each game
- **Victory condition**: All ship cells must be hit (sunk)

## Performance Benchmarks

Your agent will be tested across **1000 games** with randomly placed ship configurations. To successfully pass evaluation, you must meet the following criteria:

### Move Efficiency
- **Average move count**: ≤ 60 moves per game across all 1000 games
- **Hard limit per game**: No single game may exceed 120 moves. Games exceeding this limit will be considered failed (this is a safety measure to prevent infinite loops)

### Execution Speed
- **Per-game time limit**: Each complete game must finish in less than 2 seconds
- **Method latency**: The `target` method must average no more than 5 milliseconds per call across all evaluation scenarios

## Implementation Constraints

### Code Restrictions
- **Allowed imports**: You may only use the following modules:
  - `numpy`
  - `math`
  - `random`
  - `collections`
  - `time`
  - `__future__`
  - `itertools`
- **Prohibited operations**:
  - Any imports beyond the allowed list
  - Input/output operations (including `print` statements)
  - File system access
  - Accessing builtins or external scope beyond your code
  - Dynamic code execution: The following builtin functions are explicitly forbidden: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules (e.g., `builtins.open`, `__builtins__['eval']`)
  - NumPy I/O operations: The following NumPy functions are prohibited: `save`, `load`, `savez`, `savez_compressed`, `genfromtxt`, `savetxt`, `tofile`, `fromfile`, `memmap`, `loadtxt`, `DataSource`

### File Size Limit
- Maximum solution file size: **25 KB**

## Recommended Approach

To meet the performance targets, consider implementing a **probability heatmap** system that:

1. Tracks the likelihood of ship placements across all board cells
2. Updates probabilities dynamically based on:
   - Known hits (value `100`)
   - Miss information (values `0` through `5`)
   - Manhattan distance constraints from near-miss clues
3. Selects targets by prioritizing cells with the highest probability scores

This approach allows you to make informed guesses by considering all possible ship arrangements that remain consistent with the information gathered so far.
