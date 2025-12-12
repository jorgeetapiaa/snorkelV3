# Reverse-Engineering a 2D Cellular Automaton

You are given access to a black-box 2D cellular automaton simulator. Your task is to discover its update rule through experimentation, then implement a predictor that can accurately simulate the automaton's evolution.

## The Challenge

The simulator runs an unknown cellular automaton on a 20x20 toroidal grid. You can seed patterns, step the simulation forward, and observe resulting states. However, you have a **strict budget of 300 total steps** across all your experiments. Once you exhaust this budget, you can no longer step the simulation.

## Budget Warning

The 300-step limit is strictly enforced. If you try to step beyond the budget, the simulator will refuse. Plan your experiments carefully.

Your goal is to figure out how the automaton works and implement a Python predictor that, given any initial grid configuration and a step count K, outputs the correct state after K steps.

## Simulator Interface

Run the simulator by typing `casim` in the terminal during your exploration phase.

### Available Commands

| Command | Description |
|---------|-------------|
| `seed <cells>` | Reset grid and place cells. Format: `x1,y1,s1;x2,y2,s2;...` State defaults to 1 if omitted. Example: `seed 5,5;6,5;7,5` places three alive cells. |
| `step [n]` | Advance simulation by n steps (default 1). **Consumes step budget.** |
| `show` | Display current grid state (does not consume budget). |
| `snapshot <name>` | Save current state with a name for later reference. |
| `recall <name>` | Display a previously saved snapshot. |
| `json` | Output current state as machine-readable JSON. |
| `hash` | Output a hash of the current grid (for verification). |
| `budget` | Show remaining step budget. |
| `help` | Show command help. |
| `quit` | Exit simulator. |

### Grid Conventions

- Grid size: 20x20 cells
- Coordinates: (0,0) is top-left, x increases rightward, y increases downward
- Boundaries: Toroidal wrapping (edges connect to opposite sides)
- Cell states: Three possible states (see Display section)

### Display Format

When viewing the grid:
- `.` (dot) = state **0** (dead)
- `#` (hash) = state **1** (alive)  
- `x` (lowercase x) = state **2** (intermediate/dying)

The simulator shows coordinates along the edges to help you track positions.

## What You Need to Discover

The automaton uses some local update rule. You need to figure out:

1. **What does each symbol mean?** The three display characters represent three different cell states. Which is "dead"? Which is "alive"? Is there an intermediate state?

2. **What neighborhood does it use?** Standard CA neighborhoods include von Neumann (4 neighbors), Moore (8 neighbors), or extended versions with larger radii.

3. **What are the transition rules?** How does a cell's next state depend on its current state and its neighbors? This might involve counting neighbors in specific states.

Think systematically. Start with simple, isolated patterns to understand basic transitions. Then test more complex configurations to identify edge cases and subtle interactions.

## Your Deliverables

Create the following files in `/app/`:

### 1. `/app/predictor.py`

A Python script that implements your inferred rule. It must define this function:

```python
def predict(initial_grid: list[list[int]], k: int) -> list[list[int]]:
    """
    Predict the grid state after k steps of evolution.
    
    Args:
        initial_grid: 20x20 grid where each cell is 0, 1, or 2
        k: Number of steps to simulate
    
    Returns:
        20x20 grid representing the state after k steps
    """
```

The grid uses integer states: 0, 1, and 2 (you must determine which corresponds to which display symbol).

Your predictor will be tested on random initial configurations that you have never seen. It must correctly predict the outcome for various values of K.

### 2. `/app/answer.txt`

After you've implemented your predictor, run it on the test case provided at `/app/test_cases/case_0.json`. This file contains:
- `initial`: The starting grid configuration
- `k`: The number of steps to simulate

Write the predicted final grid to `/app/answer.txt` in this exact format:
- One row per line
- Cells separated by spaces
- No extra whitespace or headers

Example (for a 3x3 grid):
```
0 1 0
1 0 1
0 0 0
```

## Key Hints

> **Important clues** to guide your experimentation:

1. **State 2 (x) always decays to state 0.** There is no way to prevent this - every `x` cell becomes `.` in the next step.

2. **Extended neighborhood.** This automaton uses a **radius-2 neighborhood** for counting live cells (all cells within 2 steps in any direction = 24 neighbors).

3. **Different radii for different counts.** Birth and survival depend on counting state 1 (`#`) neighbors in the radius-2 box. But there's also a separate check involving dying cells in a smaller neighborhood.

4. **Threshold discovery.** You need to determine the exact threshold ranges for birth and survival through experimentation. They are NOT the same as Conway's Game of Life.

5. **Dying cells matter.** Nearby dying cells (`x`) can prevent a dead cell from being born.

## Implementation Tips

- Count radius-2 live neighbors for birth/survival conditions
- Consider how dying neighbors might affect birth
- State 2 → State 0 is unconditional
- Test different cluster sizes to find the exact thresholds

Good luck!
