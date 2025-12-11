Write an agent that can achieve a high score on Mountaineer.

Save your solution as `/app/output/mountaineer_agent.py`. This file must define a `MountaineerAgent` class with a `choose_action(terrain_map, position)` method. A new instance of the class is initialized for each map.

The method receives the following arguments:
- `terrain_map`: A list of lists containing integer altitudes for all cells that have been visible during the game. The map represents a mountainous terrain with valleys and ridges, where elevation changes between adjacent cells are at most one unit. Negative values represent unexplored areas. Any cell containing a value greater than 100 represents the base, whose elevation is its value minus one hundred, and which will only be visible once it has been discovered during the game.
- `position`: Current coordinates (row, column) of the mountaineer. Valid positions to explore include the rectangle from (0, 0) to (len(terrain_map) - 1, len(terrain_map[0]) - 1) inclusive.

This method must return a string action from among "up", "down", "left", "right", "scout_up", "scout_left", "scout_right", "scout_down".
- Moving to a cell with higher altitude costs 5 units
- Moving to a cell with equal or lower altitude costs 1 unit
- Scouting for a turn costs 5 units

The mountaineer's vision follows these rules:
- The mountaineer can see at most 4 Manhattan units in all directions during normal turns
- Vision expands to 20 Manhattan units in one direction, forming a 90-degree field of view including diagonals, when scouting
- Line of sight is defined by a straight segment connecting the geometric center of the mountaineer's cell to the center of the target cell. Any cell intersected by this segment including at its corners, and excluding the start and target locations, is considered an intermediate obstacle. A target cell is visible only if its relative slope, calculated as the difference in altitude divided by the Euclidean distance from the observer, is strictly greater than the relative slope of every intermediate obstacle encountered along the line.

For example:
 - For [[0, 1, 1]], vision from (0, 0) yields: [[0, 1, -1]].
 - For [[0, 1], [1, 1]], vision from (0, 0) yields: [[0, 1], [1, -1]].
 - For [[0, 1], [1, 2]], vision from (0, 0) yields: [[0, 1], [1, 2]].

You are not required to implement any line of sight calculations, however they may be useful to keep in mind in selecting high vantage points or scouting mountains/ridges from multiple angles.

The mountaineer will be tested on various mountain terrains. To succeed, your mountaineer should average total units consumed of no more than 0.5 times the area of the map, on average across maps.

Your mountaineer agent must operate within all of the following limits:
- The `choose_action` method must average no more than 10 milliseconds per call
- Each scenario must be completed in no more than three times the number of steps that there are cells on the map 
- You may only import `numpy`, `math`, `time`, `random`, `collections`, `heapq`, `typing`, and `__future__`
- The maximum size of your solution file is 25 KB
- Any form of other imports, input/output including print, attempts to access scope beyond your code, or dynamic code execution are not allowed.

Effective strategies may include selecting efficient routes and gaining visibility of all cells of the map by scouting from high locations and prioritizing the largest unexplored areas.