# Battleship Only Numpy: Probability-Based Targeting Agent

## Objective

Implement a Python Battleship agent using **only numpy** that efficiently locates and sinks all enemy ships using a dynamic probability heatmap strategy. Your agent must place ships and select shots based on feedback, completing each game within 50 turns.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/battleship_agent.py` and define a class named `BattleshipAgent` with the following methods:

**Method Signatures:**
```python
def place_ships(self, seed: int) -> list[tuple]:
    """Place ships on a 10×10 board and reset game state.
    
    This method initializes a new game by:
    - Resetting all game-specific state (shot history, hit tracking, probability grids)
    - Placing the agent's ships on a 10×10 board using the provided seed for deterministic placement
    
    Args:
        seed: Random seed for deterministic ship placement. The agent must use this seed
              to generate reproducible placements using numpy's random number generator.
    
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

**`place_ships(seed)`:**
- Takes a required `seed` parameter (int) for deterministic ship placement
- Agent must use this seed with numpy's random number generator (e.g., `np.random.default_rng(seed)`)
- Resets all game-specific state (shot history, hit tracking, probability grids)
- Returns a list of ship placement tuples: `(length, start_row, start_col, orientation)`
- Ship lengths: 5, 4, 3, 3, 2 (standard Battleship fleet)
- Ships must be placed fully within board boundaries (0-9 for both dimensions)
- Ships cannot overlap
- Ships cannot be adjacent to each other (including diagonal adjacency)
- Orientation must be 'H' (horizontal) or 'V' (vertical)
- Must be called at the start of each new game

**`next_shot(opponent_feedback)`:**
- Accepts string feedback from the previous shot (empty string on first call)
- Must return a tuple `(row, col)` of zero-indexed coordinates
- Coordinates must be valid integers within board boundaries (0-9 for 10x10 board)
- **Must use probability heatmap strategy** to select optimal targets (tests verify this requirement)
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
2. Agent calls `place_ships(seed)` to start a new game (resets state, places ships using the provided seed)
3. Game loop begins:
   - Agent calls `next_shot("")` for the first shot (empty string)
   - Framework computes feedback and provides it to agent
   - Agent calls `next_shot(feedback)` with the feedback string
   - Process repeats until all ships are sunk or 50 turns are reached
4. Game ends when all enemy ships are sunk or turn limit is reached

### State Management and Game Lifecycle

**Game Initialization**: Each game begins with a call to `place_ships(seed)`. This method:
- Resets all game-specific state (clears shot history, hit tracking, probability grids)
- Places the agent's ships on a 10×10 board using the provided seed for deterministic placement
- Returns the ship placements for validation

**Gameplay**: After `place_ships(seed)` is called:
- Call `next_shot("")` for the first shot (empty string indicates no previous shot)
- Call `next_shot(feedback)` for subsequent shots with feedback from the previous shot
- Continue until all enemy ships are sunk or 50 turns are reached

**Multiple Games**: The same agent instance will be used across multiple games. Each new game starts with a fresh call to `place_ships(seed)`, which resets all state. The seed may vary between games.

### State Management and Internal Attributes

Your `BattleshipAgent` class must properly manage internal state across method calls. All state variables must be initialized in the `__init__()` method, even if they are reset in `place_ships()`.

#### Required Initialization Pattern

All state variables must be initialized in `__init__()` with appropriate default values. You must use one of the specified attribute name patterns for each category:

**Required State Variables (MANDATORY):**
- **Board dimensions**: You MUST have either `board_size` OR `board_rows` (and optionally `board_cols`) attribute initialized to 10
- **Shot tracking**: You MUST have one of: `shot_grid`, `shots_taken`, or `shot_history` attribute initialized (not None)
- **Feedback tracking**: You MUST have one of: `feedback_grid` OR `feedback_history` attribute initialized (not None)
- **Ship tracking**: You MUST have one of: `remaining_ships`, `unsunk_ships`, or `ship_lengths` attribute initialized (not None)

**Additional State Variables (Recommended):**
- **Hit tracking**: List or set of cells that resulted in hits (e.g., `hits`, `hit_positions`)
- **Remaining ships**: List of ship lengths that have not yet been sunk (e.g., `remaining_ships`, `unsunk_ships`)

**Example initialization:**
```python
def __init__(self):
    self.board_size = 10
    self.ship_lengths = [5, 4, 3, 3, 2]
    
    # Initialize shot tracking (boolean grid or set)
    self.shot_grid = np.zeros((self.board_size, self.board_size), dtype=bool)
    # OR: self.shots_taken = set()
    
    # Initialize feedback storage
    self.feedback_grid = np.full((self.board_size, self.board_size), '', dtype=object)
    # OR: self.feedback_history = {}
    
    # Initialize hit tracking
    self.hits = []
    # OR: self.hit_positions = set()
    
    # Initialize remaining ships (copy of ship_lengths)
    self.remaining_ships = self.ship_lengths.copy()
    # OR: self.unsunk_ships = list(self.ship_lengths)
    
    # Additional state as needed for probability calculations
    self.last_shot = None

def place_ships(self, seed: int):
    # Reset game state
    self.shot_grid = np.zeros((self.board_size, self.board_size), dtype=bool)
    # ... other resets ...
    
    # Use seed for deterministic placement
    rng = np.random.default_rng(seed)
    
    # Use rng for random ship placement
    # ... placement logic using rng ...
```

**Important**: The `place_ships()` method should reset these values for each new game, but they must be initialized in `__init__()` first to prevent `NoneType` errors.

#### State Persistence Between Method Calls

State must be maintained and updated across multiple calls to `next_shot()` within a single game:

1. **Shot History**: Track all cells that have been shot to avoid duplicates
   - Update after each `next_shot()` call
   - Check before selecting new target

2. **Feedback History**: Store feedback from each shot to build knowledge
   - Update when `next_shot(feedback)` is called with non-empty feedback
   - Use to build constraint grid and probability heatmap

3. **Hit Tracking**: Maintain list of cells that resulted in "HIT"
   - Update when feedback is "HIT"
   - Use to prioritize adjacent cells (hunt mode)

4. **Constraint Information**: Track constraints from MISS and near-miss feedback
   - MISS: Mark cells within 5 Manhattan distance as impossible
   - Near-miss (1-5): Track minimum distance constraints

5. **Remaining Ships**: Track which ships are still unsunk
   - Update when a ship is fully sunk (all cells hit)
   - Use to adjust probability heatmap calculations

**State Flow:**
```
Game Start: place_ships() → resets all game state
Shot 1: next_shot("") → selects target, stores shot
Shot 2: next_shot(feedback) → updates state with feedback, selects next target
... continues until all ships sunk
Next Game: place_ships() → resets state again
```

#### Tracking Remaining Ships

Your agent must track which ships have been sunk to properly calculate probability heatmaps:

**Ship Sinking Logic:**
- A ship is considered sunk when all of its cells have been hit
- Ships have lengths: 5, 4, 3, 3, 2 (total 17 cells)
- When you have 17 hits, all ships are sunk

**Implementation Approaches:**

1. **Hit Count Method**: Count total hits and compare to total ship cells (17)
   - Simple but doesn't track individual ships
   - Works for game completion check

2. **Ship Tracking Method**: Track which specific ships are sunk
   - More complex but enables better probability calculations
   - Requires inferring ship positions from hits

3. **Recommended Approach**: Use hit count for simplicity
   ```python
   # In __init__()
   self.remaining_ships = self.ship_lengths.copy()
   self.total_hits = 0
   self.total_ship_cells = sum(self.ship_lengths)  # 17
   
   # In next_shot(), when feedback == "HIT"
   self.total_hits += 1
   # Check if all ships sunk: self.total_hits == self.total_ship_cells
   
   # For probability heatmap, use remaining unsunk ship lengths
   # If you can't determine which ships are sunk, use all ship lengths
   ```

**For Probability Heatmap:**
- Enumerate possible placements for each unsunk ship
- If you can't determine which ships are sunk, enumerate all ships (conservative approach)
- Update probabilities based on which ship lengths are still possible

#### Understanding the 50-Turn Hard Limit

**What is the 50-Turn Limit?**
- Each game has a maximum of 50 turns (shots)
- If you exceed 50 turns, the game is considered failed
- This limit exists to ensure your agent uses an efficient strategy, not random guessing

**Why Agents Exceed the Limit:**
1. **Inefficient targeting**: Shooting randomly or using grid-search patterns instead of probability-based targeting
2. **Poor constraint reasoning**: Not properly using MISS and near-miss feedback to eliminate impossible cells
3. **Slow hit adjacency**: Taking too long to target cells adjacent to hits
4. **Wide miss violations**: Shooting at cells that are known to be impossible (within 5 Manhattan distance of MISS)

**How to Avoid Exceeding the Limit:**

1. **Use Probability Heatmap**: Always select targets with highest probability scores
   - Enumerate all possible ship placements consistent with current knowledge
   - Calculate probability for each cell based on how many valid placements include it
   - Target highest-probability cells first

2. **Respect Constraints**: Properly handle feedback
   - MISS: Mark all cells within 5 Manhattan distance as impossible (probability = 0)
   - Near-miss (1-5): Mark cells closer than the reported distance as impossible
   - HIT: Prioritize adjacent cells (orthogonal neighbors) for next shots

3. **Efficient Hit Follow-up**: When you get a HIT, immediately target adjacent cells
   - After a HIT, the next 1-3 shots should target orthogonal neighbors
   - This "hunt mode" is much more efficient than continuing random search

4. **Avoid Duplicate Shots**: Always check shot history before selecting target
   - Never shoot at a cell that has already been shot
   - This wastes turns and can cause you to exceed the limit

5. **Track Progress**: Monitor how many hits you have
   - Total ship cells = 17 (5+4+3+3+2)
   - If you have 17 hits, all ships are sunk (game complete)
   - If you're approaching 50 turns with few hits, your strategy needs improvement

**Expected Performance:**
- Efficient agents typically complete games in 30-40 turns
- If you're consistently exceeding 45 turns, review your probability heatmap implementation
- The 50-turn limit is a hard ceiling - you must complete within this limit

**Common Pitfalls:**
- Not updating probability heatmap after each shot (using stale information)
- Ignoring near-miss constraints (shooting too close to near-miss locations)
- Not prioritizing cells adjacent to hits (continuing random search after finding a ship)
- Shooting at known wide misses (wasting turns on impossible cells)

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

## Required Implementation Strategy

**Your agent MUST implement a probability heatmap strategy.** Tests will verify that your implementation uses probabilistic targeting and constraint reasoning. To meet the performance targets and pass all tests, implement a **probability heatmap** system using numpy that:

1. **Maintains internal state**: Track which cells have been shot, what feedback was received, and build a belief grid
2. **Enumerates possible placements**: Consider all possible ship arrangements that are consistent with current knowledge
3. **Builds probability heatmap**: Use numpy arrays to compute the likelihood of ship placements across all board cells
4. **Updates dynamically**: Adjust probabilities based on:
   - Known hits (mark cell as ship, prioritize adjacent cells for continuation)
   - Miss information (exclude cell and nearby cells within Manhattan distance 5)
   - Near-miss clues (constrain possible ship locations based on Manhattan distance)
5. **Selects optimal targets**: Prioritize cells with the highest probability scores from the heatmap

This approach allows you to make informed guesses by considering all possible ship arrangements that remain consistent with the information gathered so far, using numpy for all probability calculations and array operations.

