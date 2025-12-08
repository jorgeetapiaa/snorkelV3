Your task is to write a Python agent that navigates a maze from start to finish, with an ability to breakthrough a limited number of walls.

Your solution should be saved as `/app/output/breakthrough_agent.py`. This file should define a `BreakthroughAgent` class containing a `choose_action(visible_cells, position, breakthroughs_remaining)` method.

The method receives the following arguments:
- `visible_cells`: A list of lists containing the grid, where 0 is an open cell, 1 is a wall cell, 2 is the goal cell, and -1 is an unexplored cell. This includes all values observed throughout the episode, updated each step to include the state of the agent's current position and the four directly adjacent cells. The goal cell will be visible throughout all scenarios.
- `position`: A tuple (row, col) of the agent's current location. All coordinates are zero-indexed.
- `breakthroughs_remaining`: An integer count of how many walls the agent can still breakthrough.

Your method must return a string action: one of "up", "down", "left", "right" for normal movement, or "breakthrough_up", "breakthrough_down", "breakthrough_left", "breakthrough_right" to break through an adjacent wall and move into that cell. All actions must be valid, defined as normal movement into an open cell or breakthrough movement through a wall cell. 

The maze is a rectangular grid with walls along all outer boundaries, except for the starting cell and goal cell. Every maze is solvable without any breakthroughs, but optimal play typically involves using them strategically to avoid lengthy detours. 

Your agent will be evaluated across mazes of varying sizes and complexity. Each scenario will be evaluated against a baseline approach consisting of the number of steps to solve the maze by following the left or the right wall, and the average improvement in number of steps to solve the maze compared with the baseline approach should be at least 50% across all scenarios tested. 

Your agent must operate within all of the following limits to pass evaluation:
- The `choose_action` method must average no more than 10 milliseconds per call.
- You may only import `numpy`, `math`, `time`, `random`, `collections`, `heapq`, `typing`, and `__future__`. Any form of other imports, input/output including print statements, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 20 KB.

Effective strategies may include systematic exploration and efficient use of breakthroughs.