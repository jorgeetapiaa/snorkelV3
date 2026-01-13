# Minesweeper: Probabilistic Flagging Agent

## Objective

Implement a CLI Minesweeper solver that uses probabilistic inference to select safe cells and flag likely mines. Your agent must efficiently clear all non-mine cells using deterministic inference and probabilistic reasoning to identify and flag mine locations.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/minesweeper_agent.py` and define a class named `MinesweeperAgent` with the following method:

**Method Signature:**
```python
def next_move(self, board) -> tuple[str, int, int]
```

### Method Specification

The `next_move` method accepts a single parameter:

- **`board`**: A two-dimensional list (list of lists) of integers representing the current game state. Each cell contains one of the following values:
  - `-1`: Cell has not been revealed yet (unknown)
  - `0` through `8`: Revealed cell showing the number of adjacent mines (0 means no adjacent mines)
  - `-2`: Cell has been flagged as a mine

The method must return a tuple `(action, row, col)` where:
- **`action`**: A string that is either `'reveal'` or `'flag'`
- **`row`**: Zero-indexed row coordinate (integer)
- **`col`**: Zero-indexed column coordinate (integer)

Both coordinates must be valid integers within the board boundaries.

## Game Configuration

### Board Setup
- **Grid dimensions**: 16 rows × 30 columns
- **Number of mines**: 99
- **First move guarantee**: The first cell clicked will never contain a mine (mines are placed after the first move)
- **Reveal cascade**: Clicking a cell with 0 adjacent mines automatically reveals all adjacent cells (and continues cascading)
- **Victory condition**: All non-mine cells must be revealed
- **Loss condition**: Revealing a cell that contains a mine ends the game

## Performance Benchmarks

Your agent will be tested across **150 games** with randomly placed mine configurations. To successfully pass evaluation, you must meet the following criteria:

### Success Rate
- **Minimum success rate**: ≥90% of games must be completed successfully (all non-mine cells revealed without hitting a mine)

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

To meet the performance targets, consider implementing a strategy that combines:

1. **Deterministic inference**: Use revealed numbers to identify cells that must be mines or must be safe
2. **Probabilistic reasoning**: For ambiguous situations, calculate the probability that each unknown cell contains a mine based on constraints from revealed numbers. Use this to flag likely mines proactively.
3. **Flagging strategy**: When probabilistic inference indicates a cell has a high probability of being a mine (e.g., >0.5 or based on threshold analysis), flag it rather than revealing it. This helps avoid accidental mine hits and improves overall success rate.
4. **Efficient search**: Prioritize moves that maximize information gain or minimize risk

This approach allows you to make informed decisions by considering all possible mine arrangements that remain consistent with the information gathered so far, while proactively flagging likely mines to improve safety and success rate.

