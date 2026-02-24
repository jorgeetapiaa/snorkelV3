# Minesweeper: ASCII-Based CLI Solver

## Objective

Implement a Python solver script that plays Minesweeper by reading ASCII board states from stdin and outputting reveal/flag commands to stdout. Your solver must achieve at least a 90% success rate on random 16×30 boards with 99 mines.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/solver.py` and must be executable as a standalone Python script.

### Interface Specification

The harness program at `/app/harness.py` will:
1. Spawn your solver as a subprocess
2. Send ASCII board states to your solver's stdin
3. Read commands from your solver's stdout
4. Execute moves and track game outcomes

**Your solver must:**
- Read ASCII board representations from stdin (one board per game turn)
- Parse the board state
- Output commands to stdout in the format: `reveal <row> <col>` or `flag <row> <col>`
- Continue reading and responding until the game ends

### ASCII Board Format

The harness sends board states in ASCII format where:
- `?` = unrevealed cell (unknown)
- `F` = flagged cell (marked as mine)
- ` ` (space) = revealed empty cell (0 adjacent mines)
- `1` through `8` = revealed cell showing the number of adjacent mines

**Board transmission format:**
```
<row 0>
<row 1>
...
<row 15>
END_BOARD
```

Each row is exactly 30 characters (one per column). After the board, the harness sends `END_BOARD` on a separate line to indicate the end of the board state.

### Command Format

Your solver must output commands in the following format:
- `reveal <row> <col>` - Reveal the cell at the specified coordinates
- `flag <row> <col>` - Flag/unflag the cell at the specified coordinates

**Coordinates:**
- Zero-indexed (0 to 15 for rows, 0 to 29 for columns)
- Must be valid integers within board boundaries
- One command per line

**Example:**
```
reveal 8 15
flag 3 7
reveal 0 0
```

## Game Configuration

### Board Setup
- **Grid dimensions**: 16 rows × 30 columns
- **Number of mines**: 99
- **First move guarantee**: The first cell clicked will never contain a mine (mines are placed after the first move)
- **Reveal cascade**: Clicking a cell with 0 adjacent mines automatically reveals all adjacent cells (and continues cascading)
- **Victory condition**: All non-mine cells must be revealed
- **Loss condition**: Revealing a cell that contains a mine ends the game

## Performance Benchmarks

Your solver will be tested across **100 games** with randomly placed mine configurations. To successfully pass evaluation, you must meet the following criteria:

### Success Rate
- **Minimum success rate**: ≥90% of games must be completed successfully (all non-mine cells revealed without hitting a mine)

## Implementation Approach

To meet the performance targets, consider implementing a strategy that combines:

1. **Deterministic inference**: Use revealed numbers to identify cells that must be mines or must be safe
2. **Probabilistic reasoning**: For ambiguous situations, calculate the probability that each unknown cell contains a mine based on constraints from revealed numbers
3. **Efficient search**: Prioritize moves that maximize information gain or minimize risk

This approach allows you to make informed decisions by considering all possible mine arrangements that remain consistent with the information gathered so far.

## Logging

The harness automatically logs all moves to `/app/moves.log` in CSV format:
```
game_id,move_num,action,row,col,result
1,1,reveal,8,15,continue
1,2,flag,3,7,continue
...
```

You do not need to create or write to this file yourself.

## Running the Harness

The harness program is located at `/app/harness.py`. To test your solver:

```bash
python3 /app/harness.py
```

The harness will:
1. Check that `/app/output/solver.py` exists
2. Spawn your solver as a subprocess
3. Run 100 games
4. Display progress and final success rate
5. Exit with code 0 if success rate ≥90%, code 1 otherwise

## Example Interaction Flow

1. Harness sends initial board state (after first safe click):
   ```
   ??????????????????????????
   ??????????????????????????
   ...
      1 2 1
   ...
   END_BOARD
   ```

2. Solver reads board, analyzes, outputs:
   ```
   reveal 5 10
   ```

3. Harness processes move, sends updated board:
   ```
   ??????????????????????????
   ...
   END_BOARD
   ```

4. Process repeats until game ends (win or loss)

## Notes

- The solver must handle the game loop correctly: read board, output command, repeat
- Invalid commands (out of bounds, wrong format) will be ignored by the harness
- The solver should flush stdout after each command to ensure timely communication
- Board states are sent line-by-line, so read until you see `END_BOARD`
- You may use numpy, math, random, collections, itertools, and other standard library modules
- The solver should be efficient enough to complete 100 games in a reasonable time

