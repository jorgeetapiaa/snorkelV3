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

### Classic Mancala Mechanics

- **Initial state**: 4 stones in each of the 12 pits (6 per player). Player 0's store starts with 0 stones. Player 1's store starts with 2 stones (starting bonus to balance the first-player advantage).
- **Sowing**: When you select a pit, pick up all stones from that pit and sow them one by one in counter-clockwise order, including your store but skipping your opponent's store

### Core Rules

1. **Starting Bonus**: Player 1 (the second player) starts with 2 stones in their store. This compensates for the first-player advantage in Mancala.

2. **First Move Restrictions**: To further balance the first-player advantage, the first move of the game has restrictions:
   - Cannot move from the rightmost pit (pit 5)
   - Cannot capture on the first move
   - Cannot get an extra turn on the first move (stones that would land in store are skipped)

3. **Compensatory Turn**: After the first player's first move, the second player gets an automatic extra turn. This means:
   - First player moves once
   - Second player moves twice in a row (their normal turn + compensatory turn)
   - Then normal alternating continues

4. **Capture**: If your last stone lands in an empty pit on your side, you capture all stones from the opposite pit (on your opponent's side). The captured stones plus the capturing stone are placed in your store.

5. **Extra Turn**: If your last stone lands in your store, you get an extra turn. There is no limit to the number of consecutive extra turns.

6. **Defensive Moves**: Pits with exactly 2 stones are protected from capture on the next turn. This protection expires after one turn. This rule adds strategic depth by allowing players to defend valuable pits.

7. **Positional Scoring**: At game end, stones remaining in pits give bonus points:
   - Rightmost pit (pit 5): +1 point per stone
   - Second rightmost (pit 4): +0.5 points per stone (rounded down)

### Game End and Victory

- **Game end**: The game ends when all pits on one side are empty. Remaining stones on the other side are moved to that player's store, and positional scoring bonuses are applied.
- **Victory**: The player with the most stones in their store (including all bonuses) wins. Ties count as half a win in evaluation.

## Performance Benchmarks

Your agent will be tested across **75 games** against a provided opponent program. Players alternate going first each game (agent goes first in even-numbered games, opponent goes first in odd-numbered games). To successfully pass evaluation, you must meet the following criteria:

### Win Rate Requirement
- **Minimum win rate**: ≥ 60% (including ties as 0.5 wins)
- Games are played from standard starting positions
- The opponent program uses minimax search with depth 5 plies and an enhanced evaluation function, making it more challenging but still beatable by a strong agent with deeper search (7+ plies)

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

