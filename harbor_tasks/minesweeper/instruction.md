Your task is to write a Python agent that plays Minesweeper using deterministic inference and probabilistic reasoning.

Save your solution as `/app/output/minesweeper_agent.py`. This file should define a `MinesweeperAgent` class containing a `next_move(board)` method.

The `next_move` method receives one argument:
- `board`: A 2D list (list of lists) representing the current state of the Minesweeper board. The board is 16×16 cells. Each cell can be:
  - `-1`: Hidden cell (not yet revealed, not flagged)
  - `-2`: Flagged cell (marked by the agent as containing a mine)
  - `0-8`: Revealed cell showing the number of adjacent mines (0 means no adjacent mines, 8 means all 8 neighbors are mines)

Your method must return a tuple `(action, row, col)` where:
- `action` is either the string `'reveal'` or `'flag'`
- `row` is an integer between 0 and 15 (0-indexed row position)
- `col` is an integer between 0 and 15 (0-indexed column position)

## Game Rules

Minesweeper is played on a 16×16 grid containing 40 mines randomly placed at the start of each game.

- **Revealing a cell**: If the cell contains a mine, the game is lost immediately. Otherwise, the cell reveals a number (0-8) indicating how many of its 8 neighbors contain mines. If a revealed cell shows 0, all adjacent hidden cells are automatically revealed (cascade effect).
- **Flagging a cell**: Marks a cell as potentially containing a mine. Flagging does not reveal the cell or affect game state, but helps track suspected mines.
- **First move**: The first cell revealed is always safe (if a mine would be hit, the board is regenerated).
- **Win condition**: The game is won when all non-mine cells are revealed.
- **Loss condition**: The game is lost if a mine is revealed.

## Strategy Requirements

Your agent must use two complementary approaches:

1. **Deterministic Inference**: 
   - For each revealed cell with count N, if exactly N neighbors are already flagged, then all remaining hidden neighbors must be safe.
   - For each revealed cell with count N, if exactly (hidden_neighbors - N) neighbors are hidden and unflagged, then all those hidden neighbors must be mines.
   - Use constraint propagation to identify all cells that must be mines or must be safe based on revealed information.

2. **Probabilistic Reasoning**:
   - When no deterministic moves are available, calculate the probability that each hidden cell contains a mine.
   - Consider the remaining mine count and how constraints interact.
   - Choose the cell with the lowest mine probability for revealing.
   - Only flag cells when you have high confidence (>90% probability) they contain mines.

## Success Criteria

Your agent will be evaluated on 500 randomly generated 16×16 boards with 40 mines each. To pass:

- **Win Rate**: Achieve at least a 72% success rate (win at least 360 out of 500 games)
- **Performance**: Average move time must be under 4.0 milliseconds per move
- **Legal Moves**: All moves must be valid:
  - Coordinates must be within bounds (0-15 for both row and col)
  - Cannot reveal a cell that is already revealed (value 0-8)
  - Cannot reveal a cell that is already flagged (value -2)
  - Cannot flag a cell that is already revealed

## Constraints

- **No I/O**: You may not use `print`, `input`, file operations, or any form of input/output
- **Limited Imports**: You may only import: `numpy`, `math`, `random`, `collections`, `time`, `typing`, `__future__`, and `itertools`
- **File Size**: The solution file must not exceed 40 KB
- **No Dynamic Code**: You may not use `eval`, `exec`, or any form of dynamic code execution
- **No External Access**: You may not access builtins, scope beyond your code, or attempt to modify the test environment

## Implementation Hints

- **Constraint Satisfaction**: Each revealed cell with count N creates constraints on its neighbors. Build a constraint system and solve for definite mines and safe cells.
- **Set Operations**: Use efficient set operations to find cells that must be mines (all constraints agree) or must be safe (no constraint requires them as mines).
- **Probability Calculation**: For uncertain cells, consider the remaining mine count and divide by the number of uncertain cells, accounting for constraint interactions.
- **Performance**: Cache neighbor lists for each cell position, use efficient data structures, and avoid deep recursion or expensive computations to meet the 4ms target.
- **Edge Cases**: Handle the first move (always safe), near-win states, and boards with tight constraints requiring probabilistic reasoning.
