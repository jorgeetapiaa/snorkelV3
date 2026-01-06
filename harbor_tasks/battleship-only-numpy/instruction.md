# Battleship Only Numpy: Probability-Based Targeting Agent

## Objective

Implement a Python Battleship agent using **only numpy** that efficiently locates and sinks all enemy ships using a dynamic probability heatmap strategy. Your agent must place ships and select shots based on feedback, completing each game within 50 turns.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/battleship_agent.py` and define a class named `BattleshipAgent` with the following methods:

**Method Signatures:**
```python
def place_ships(self, rows: int, cols: int) -> list[tuple]:
    """Place ships on a rows x cols board.
    
    Returns a list of tuples, where each tuple represents a ship with format:
    (length, start_row, start_col, orientation), where orientation is either
    'H' for horizontal or 'V' for vertical. All placements must be fully within
    the board, and ships cannot overlap or be adjacent (including diagonally).
    """
    pass

def next_shot(self, opponent_feedback: str) -> tuple[int, int]:
    """Select the next target cell based on opponent feedback.
    
    Args:
        opponent_feedback: String feedback from previous shot:
            - "HIT": Direct hit on a ship cell
            - "MISS": Wide miss (no ship within 5 Manhattan distance units)
            - "1" through "5": Near miss (closest ship is this many Manhattan
              distance units away)
            - Empty string "" on the first call (no previous shot)
    
    Returns:
        Tuple (row, col) of zero-indexed coordinates for the next shot.
    """
    pass
```

### Method Specifications

**`place_ships(rows, cols)`:**
- Accepts board dimensions as integers
- Returns a list of ship placement tuples: `(length, start_row, start_col, orientation)`
- Ship lengths: 5, 4, 3, 3, 2 (standard Battleship fleet)
- Ships must be placed fully within board boundaries
- Ships cannot overlap
- Ships cannot be adjacent to each other (including diagonal adjacency)
- Orientation must be 'H' (horizontal) or 'V' (vertical)

**`next_shot(opponent_feedback)`:**
- Accepts string feedback from the previous shot (empty string on first call)
- Must return a tuple `(row, col)` of zero-indexed coordinates
- Coordinates must be valid integers within board boundaries (0-9 for 10x10 board)
- Should use probability heatmap to select optimal targets
- Must not repeat shots (duplicate shots will cause test failure)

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

### Game Flow

1. The evaluation framework places ships randomly on the board
2. Agent calls `place_ships(10, 10)` to place its own ships (placement is validated)
3. Game loop begins:
   - Agent calls `next_shot("")` for the first shot (empty string)
   - Framework computes feedback and provides it to agent
   - Agent calls `next_shot(feedback)` with the feedback string
   - Process repeats until all ships are sunk or 50 turns are reached
4. Game ends when all enemy ships are sunk or turn limit is reached

### Feedback Format

The `opponent_feedback` parameter contains the result of the previous shot:
- `"HIT"`: Direct hit on a ship cell
- `"MISS"`: Wide miss — no ship exists within 5 Manhattan distance units
- `"1"` through `"5"`: Near miss — the closest ship cell is located exactly this many Manhattan distance units away
- `""`: Empty string on the first call (no previous shot exists)

## Performance Benchmarks

Your agent will be tested across **200 games** with randomly placed ship configurations. To successfully pass evaluation, you must meet the following criteria:

### Move Efficiency
- **Hard limit per game**: No single game may exceed 50 turns. Games exceeding this limit will be considered failed
- **Completion requirement**: All 200 games must complete successfully (all ships sunk)
- **Average performance target**: ≤ 45 turns per game (informational, not a hard requirement for passing)

## Implementation Constraints

### Code Restrictions
- **Allowed imports**: You may **only** use the following module:
  - `numpy`
- **Prohibited operations**:
  - Any imports beyond `numpy`
  - Input/output operations (including `print` statements)
  - File system access
  - Accessing builtins or external scope beyond your code
  - Dynamic code execution: The following builtin functions are explicitly forbidden: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules (e.g., `builtins.open`, `__builtins__['eval']`)
  - NumPy I/O operations: The following NumPy functions are prohibited: `save`, `load`, `savez`, `savez_compressed`, `genfromtxt`, `savetxt`, `tofile`, `fromfile`, `memmap`, `loadtxt`, `DataSource`

### File Size Limit
- Maximum solution file size: **25 KB**

## Recommended Approach

To meet the performance targets, consider implementing a **probability heatmap** system using numpy that:

1. **Maintains internal state**: Track which cells have been shot, what feedback was received, and build a belief grid
2. **Enumerates possible placements**: Consider all possible ship arrangements that are consistent with current knowledge
3. **Builds probability heatmap**: Use numpy arrays to compute the likelihood of ship placements across all board cells
4. **Updates dynamically**: Adjust probabilities based on:
   - Known hits (mark cell as ship, prioritize adjacent cells for continuation)
   - Miss information (exclude cell and nearby cells within Manhattan distance 5)
   - Near-miss clues (constrain possible ship locations based on Manhattan distance)
5. **Selects optimal targets**: Prioritize cells with the highest probability scores from the heatmap

This approach allows you to make informed guesses by considering all possible ship arrangements that remain consistent with the information gathered so far, using numpy for all probability calculations and array operations.

