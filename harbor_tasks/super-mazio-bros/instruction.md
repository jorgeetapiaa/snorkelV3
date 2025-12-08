You are writing an agent for Super Mazio Bros.

Save your solution as `/app/output/super_mazio_agent.py`. This file must define a `SuperMazioAgent` class with a `choose_action(map_layout, position, jumps_remaining)` method.

The method receives the following arguments:
- `map_layout`: A list of lists with information on explored cells. The value 0 represents open paths Mazio can walk on, 1 represents walls, while -1 represents unexplored areas. All levels start at cell (0, 0) with three jumps available, and end at the bottom-right corner of each world. Any explored areas remain on the map throughout each game.
- `position`: Current coordinates (row, column).
- `jumps_remaining`: How many more super jumps Mazio can perform.

Your method must return a string action: "up", "down", "left", or "right" for regular movement, or "jump_up", "jump_down", "jump_left", or "jump_right" to jump while moving that cardinal direction, i.e. Mazio can jump onto walls. Any walking into walls from open paths without jumping or walking beyond the map results in game over, while Mazio can walk on adjacent wall cells when already on a wall, and naturally steps down off a wall when moving from a wall to an open path. Jumps from path to path or wall to wall simply use up the jump and result in normal movement with no other effect.

Mazio's vision follows these rules:
- He starts with a vision radius of 1, seeing only the current cell and the four cells directly adjacent.
- The vision radius expands to 2 on any wall, including the current cell plus twelve total cells in a diamond around Mazio. 

Mazio will be tested on various world maps against Lazio who simply follows the wall making only left-hand turns until the final cell is in sight and Roshi who makes right-hand turns whenever possible until the bottom-right cell is in sight. To succeed, Mazio must complete at least half of worlds in at least 30% fewer steps than the best score among the two other characters.

Your Mazio agent must operate within all of the following limits to pass evaluation:
- The `choose_action` method must average no more than 5 milliseconds per call.
- You may only import `numpy`, `math`, `time`, `random`, `collections`, `heapq`, `typing`, and `__future__`. Any form of other imports, input/output including print statements, attempts to access scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 30 KB.

Effective strategies may include planning optimal jump sequences, and using jumps to expand your vision and find shortcuts through each world.