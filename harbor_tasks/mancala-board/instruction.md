# Mancala Board: Alpha-Beta Search Agent

## Objective

Implement a Python Mancala agent capable of playing Mancala using alpha-beta search with heuristic evaluation. Your agent must achieve a win rate of at least 60% against a provided opponent program.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/mancala_agent.py` and define a class named `MancalaAgent` with the following method:

**Method Signature:**
```python
def select_pit(self, board) -> int
```

### Method Specification

The `select_pit` method accepts a single parameter:

- **`board`**: A list or array of 14 integers representing the current game state. The board layout is:
  - Indices 0-5: Player 0's pits (left to right)
  - Index 6: Player 0's store
  - Indices 7-12: Player 1's pits (left to right)
  - Index 13: Player 1's store

The method must return an integer between 0 and 5, representing the index of the pit on your side (player 0) from which to move. The selected pit must contain at least one stone (i.e., `board[pit_index] > 0`).

## Game Rules

### Standard Mancala Mechanics

- **Initial state**: 4 stones in each of the 12 pits (6 per player), 0 stones in both stores
- **Sowing**: When you select a pit, pick up all stones from that pit and sow them one by one in counter-clockwise order, including your store but skipping your opponent's store
- **Extra turn**: If the last stone lands in your store, you get another turn
- **Capture**: If the last stone lands in an empty pit on your side, you capture that stone plus all stones in the opponent's pit directly opposite, placing them all in your store
- **Game end**: The game ends when all pits on one side are empty. Remaining stones on the other side are moved to that player's store
- **Victory**: The player with the most stones in their store wins. Ties count as half a win in evaluation

## Performance Benchmarks

Your agent will be tested across **20 games** against a provided opponent program, with the starting player alternating between games. To successfully pass evaluation, you must meet the following criteria:

### Win Rate Requirement
- **Minimum win rate**: ≥ 60% (including ties as 0.5 wins)
- Games are played from standard starting positions
- The opponent program uses minimax search with depth 4 (four-ply lookahead, slightly weaker than agent's depth 5) and a strong evaluation function matching the agent's, with move ordering for efficiency

## Implementation Constraints

### Algorithm Requirements
- **Alpha-beta search**: You must implement alpha-beta pruning (not just minimax)
- **Heuristic evaluation**: Use a heuristic function to evaluate non-terminal positions
- **Extra turn handling**: Properly handle extra turns in your search (when a move ends in your store, continue searching from the same player's perspective)

### Code Restrictions
- **Allowed imports**: You may only use the following modules:
  - `numpy`
- **Prohibited operations**:
  - Any imports beyond numpy
  - Input/output operations (including `print` statements)
  - File system access
  - Accessing builtins or external scope beyond your code
  - Dynamic code execution: The following builtin functions are explicitly forbidden: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules
  - NumPy I/O operations: The following NumPy functions are prohibited: `save`, `load`, `savez`, `savez_compressed`, `genfromtxt`, `savetxt`, `tofile`, `fromfile`, `memmap`, `loadtxt`, `DataSource`

### File Size Limit
- Maximum solution file size: **35 KB**

## Recommended Approach

To meet the performance targets, consider implementing:

1. **Alpha-beta search** with appropriate depth (typically 4-6 plies)
2. **Heuristic evaluation function** that considers:
   - Store difference (your store - opponent's store)
   - Pit advantage (total stones in your pits vs opponent's pits)
   - Capture opportunities
   - Positional factors (e.g., stones near your store)
3. **Proper extra turn handling**: When a move results in an extra turn, continue the search from the same player's perspective
4. **Move ordering**: Consider ordering moves by immediate value to improve alpha-beta pruning efficiency

