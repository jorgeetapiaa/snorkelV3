# Battleship TCP: Network-Connected Probability-Based Targeting Agent

## Objective

Build an autonomous Battleship solver that connects to a provided TCP referee server, maintains a 10x10 belief grid, and fires one coordinate per turn using a probability-density hunt/target strategy. Sink all ships within the shot limit without repeating guesses, then output the final reconstructed board to `/app/fleet.txt`.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/battleship_tcp_agent.py` and define a class named `BattleshipTCPAgent` with the following method:

**Method Signature:**
```python
def play_game(self, host: str, port: int) -> None
```

### Method Specification

The `play_game` method accepts two parameters:

- **`host`**: String hostname or IP address of the TCP referee server (typically `"localhost"` or `"127.0.0.1"`)
- **`port`**: Integer port number where the referee server is listening

The method must:
- Connect to the TCP referee server at the specified host and port
- Maintain an internal 10x10 belief grid (same representation as battleship-hidden)
- Use a probability-density hunt/target strategy to select shots
- Fire one coordinate per turn via TCP
- Track all shots to avoid duplicates
- Record all shots fired during the game (in order)
- Continue until all ships are sunk or the shot limit is reached
- Output the final reconstructed board to `/app/fleet.txt` upon game completion
- Output shot sequences to `/app/shots.json` in JSON format (see Output Requirements below)

### TCP Communication Protocol

The agent communicates with the referee via a line-based TCP protocol:

**Agent → Referee:**
- Send shot coordinates: `"ROW COL\n"` (e.g., `"5 7\n"`)
- Both row and col are zero-indexed integers (0-9)
- Each message must be terminated with a newline character

**Referee → Agent:**
- `"HIT\n"` - Direct hit on a ship cell
- `"MISS\n"` - Wide miss (no ship within 5 Manhattan distance units)
- `"1\n"` through `"5\n"` - Near miss (the closest ship cell is located exactly this many Manhattan distance units away)
- `"WON\n"` - All ships sunk, game complete
- `"LOST\n"` - Game lost (e.g., shot limit exceeded, invalid shot, or connection error)

### Internal Belief Grid

Your agent should maintain an internal board representation (same as battleship-hidden):
- `-1`: Cell has not been targeted yet (unknown)
- `0`: Wide miss — no ship exists within 5 Manhattan distance units
- `1` through `5`: Near miss — the closest ship cell is located exactly this many Manhattan distance units away
- `100`: Direct hit on a ship cell

Update this grid based on referee responses to inform your probability heatmap.

### Constraint Implementation Details

**Near-Miss Constraint Implementation:**

When a near-miss response `k` (where `k` is 1, 2, 3, 4, or 5) is received at cell `(r0, c0)`, you must NOT shoot at any cell `(r, c)` where the Manhattan distance is less than `k`. The Manhattan distance between two cells is calculated as: `abs(r - r0) + abs(c - c0)`.

**Correct implementation:**
```python
# For each near-miss at (r0, c0) with distance k
for r in range(10):
    for c in range(10):
        manhattan_dist = abs(r - r0) + abs(c - c0)
        if manhattan_dist < k:
            # Exclude this cell from being shot
            # (unless it's adjacent to a HIT - see exception below)
```

**Exception:** Cells adjacent to a HIT (Manhattan distance = 1 from any hit) are allowed to finish sinking a ship, even if they violate the near-miss constraint. This is because you know there's a ship at the HIT location and need to complete it.

**Example:** If you receive a near-miss response `"3\n"` at cell `(0, 0)`, this means the closest ship cell is exactly 3 Manhattan distance units away. You must exclude all cells with distance 0, 1, or 2 from `(0, 0)`. Valid targets would be cells at distance 3 or greater, such as `(0, 3)`, `(1, 2)`, `(3, 0)`, etc.

**Common Error to Avoid:** Do NOT use row-by-row or column-by-column exclusion methods. You must check the full Manhattan distance for each cell individually. For example, incorrectly excluding cells based only on row distance or column distance will violate the constraint semantics.

**Wide Miss Constraint Implementation:**

When a `"MISS\n"` response is received at cell `(r0, c0)`, you must mark all cells within Manhattan distance ≤ 5 as wide misses (value `0` in your belief grid). This means no ship can exist within 5 Manhattan distance units of a wide miss.

**Correct implementation:**
```python
# When MISS is received at (r0, c0)
for r in range(10):
    for c in range(10):
        manhattan_dist = abs(r - r0) + abs(c - c0)
        if manhattan_dist <= 5:
            # Mark as wide miss (value 0)
            belief_grid[r][c] = 0
```

**Important:** The constraint checking must happen both during heatmap generation (when enumerating possible ship placements) and during target selection (when choosing which cell to shoot next). This ensures your agent never violates these constraints.

### Output Requirements

Upon game completion (either `"WON\n"` or `"LOST\n"`), your agent must write two output files:

**1. Shot Sequences (`/app/shots.json`):**

Your agent must write shot sequences to `/app/shots.json` in the following JSON format:
```json
{
  "shots": [[5, 7], [3, 2], [1, 4], ...],
  "outcome": "won"
}
```

Where:
- `"shots"`: A list of shot coordinates, each as `[row, col]` (zero-indexed integers 0-9), in the order they were fired
- `"outcome"`: String indicating game outcome: `"won"` if `"WON\n"` was received, `"lost"` otherwise

**2. Final Board (`/app/fleet.txt`):**

Your agent must write the final reconstructed board to `/app/fleet.txt` in the following format:

- A 10x10 text grid with one row per line
- `X` for cells that were hit (value `100` in belief grid)
- `.` for cells that were missed (value `0` or `1-5` in belief grid)
- `?` for cells that were never shot (value `-1` in belief grid) — these represent cells that were not targeted during gameplay
- No spaces between characters
- Exactly 10 lines, each with exactly 10 characters
- Only cells that were actually shot should be marked as `X` or `.`; all other cells should be `?`

**Important Implementation Details:**
- Every shot fired must be recorded in both `shots.json` and `fleet.txt`
- The `fleet.txt` file should mark ALL cells that were actually shot (tracked in your `fired_shots` set or equivalent), not just cells that have been updated in the belief grid
- Ensure shots are added to your tracking structures (shot list and shot set) immediately after sending the shot to the referee, before processing the response. This guarantees that every shot is recorded even if an exception occurs during response processing
- The shot count in `shots.json` must exactly match the number of cells marked as `X` or `.` in `fleet.txt`

**Example output:**
```
..........
..........
...X......
...X......
...X......
..........
..........
..........
..........
..........
```

## Game Configuration

### Board Setup
- **Grid dimensions**: 10 rows × 10 columns (standard Battleship board)
- **Ship fleet**: Five vessels with the following lengths: 5, 4, 3, 3, and 2
- **Ship characteristics**:
  - Each ship occupies exactly one cell in width
  - Ships may be oriented either horizontally or vertically
  - Ships cannot overlap
  - Ships cannot be adjacent to each other (including diagonal adjacency)
- **Ship placement**: Generated randomly by the TCP referee server for each game (seeded for reproducible testing)
- **Victory condition**: All ship cells must be hit (sunk)

### Shot Limit
- **Hard limit per game**: No single game may exceed 100 shots. Games exceeding this limit will result in `"LOST\n"` from the referee.

## Performance Benchmarks

Your agent will be tested across 20 games with randomly placed ship configurations. To successfully pass evaluation, you must meet the following criteria:

### Shot Efficiency
- **Hard limit per game**: No single game may exceed 100 shots (prevents infinite loops)
- **Completion requirement**: All 20 test games must complete successfully (all ships sunk)
- **Average shots threshold**: Average shots per game must be ≤ 50 (calculated excluding games exceeding hard limit and the 10 worst games)
- **Instance threshold**: At least 80% of games (16 out of 20) must meet the average threshold (≤ 50 shots)
- **Failure rate**: Up to 30% of games (6 out of 20) may exceed the hard limit (100 shots). These games are excluded from average calculation.
- **Note**: The evaluation excludes games exceeding the hard limit and the 10 worst-performing games when calculating the average, allowing for some difficult game instances while still requiring consistent performance.

### Output Requirements
- `/app/shots.json` must be created with valid JSON containing shot sequences and outcome
- `/app/fleet.txt` must be created with valid 10x10 text grid format
- All games must result in victory (`"WON\n"`)
- Shot sequences must contain valid in-bounds coordinates (0-9 for both row and col)
- No duplicate shots within a single game
- Shot sequences will be replayed against the referee to verify actual TCP communication occurred
- **Critical:** The number of shots in `shots.json` must exactly match the number of cells marked as `X` or `.` in `fleet.txt`. Every shot fired must be recorded in both files. Track shots immediately after sending (before processing response) to ensure no shots are missed.

## Implementation Constraints

### Code Restrictions
- **Allowed imports**: You may use the following modules:
  - `socket` (required for TCP communication)
  - `json` (required for writing shot sequences)
  - `numpy`
  - `math`
  - `random`
  - `collections`
  - `time`
  - `__future__`
  - `itertools`
- **Required operations**:
  - File I/O is allowed for writing `/app/fleet.txt` and `/app/shots.json`
  - TCP socket communication is required for referee interaction
- **Prohibited operations**:
  - Any imports beyond the allowed list
  - Print statements (except for debugging, which should be removed)
  - Reading files other than what's necessary for the task
  - Dynamic code execution: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules
  - The builtin `input()` function
  - NumPy I/O operations: The following NumPy functions are prohibited: `save`, `load`, `savez`, `savez_compressed`, `genfromtxt`, `savetxt`, `tofile`, `fromfile`, `memmap`, `loadtxt`, `DataSource`

### File Size Limits
- **File size limit removed**: Focus on implementing correct algorithms rather than code size optimization. Write clear, maintainable code.

## Recommended Approach

To successfully implement the agent, consider implementing:

1. **Probabilistic Heatmap**: Track the likelihood of ship placements across all board cells by enumerating all possible ship arrangements consistent with current knowledge.

2. **Constraint Reasoning**: Update probabilities dynamically based on:
   - Known hits (value `100`)
   - Miss information (values `0` through `5`)
   - Manhattan distance constraints from near-miss clues
   
   **Critical Implementation Note:** Constraints must be checked using proper Manhattan distance calculations: `manhattan_dist = abs(r1 - r2) + abs(c1 - c2)`. Do NOT use row-by-row or column-by-column exclusion methods, as these will incorrectly implement the constraint semantics. Constraint checking should happen both during heatmap generation (when enumerating possible ship placements) and during target selection (when choosing which cell to shoot next).

3. **Target Selection**: Prioritize cells with the highest probability scores from the heatmap, avoiding already-fired coordinates.

4. **TCP Communication**: Properly handle socket connections, ensuring all data is sent and received correctly with proper newline handling.

5. **Shot Tracking**: Maintain a set of fired coordinates to prevent duplicates and ensure efficient targeting.

This approach allows you to make informed guesses by considering all possible ship arrangements that remain consistent with the information gathered so far.

