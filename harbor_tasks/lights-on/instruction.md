Your task is to write a Python agent that plays a grid puzzle game: Lights-On.

Save your solution as /app/output/lights_agent.py. This file should define a LightsAgent class containing a plan_moves(grid, max_cluster_size) method.

The method receives two arguments:
- grid: A list of lists of integers, where 0 indicates a light is OFF and 1 indicates a light is ON.
- max_cluster_size: An integer specifying the maximum allowed size of any four-connected cluster of identical lights (either all ON or all OFF) before the game ends.

Your method must return a list of tuples, where each tuple (row, col) represents a move coordinate, 0-indexed. 

The game mechanics are straightforward. When a move is executed at a specific row and column, the game identifies its four-connected neighbors that share the same state, ON or OFF. This entire cluster toggles state, from OFF to ON or from ON to OFF.

Your solution will be evaluated on a range of grids and values of max_cluster_size. During evaluation, the game executes your planned moves one by one. After each move, the game computes the sizes of all four-connected clusters of ON lights and all four-connected clusters of OFF lights. As soon as any such cluster reaches a size greater than or equal to max_cluster_size, the game ends immediately. If all of your planned moves are exhausted before any cluster reaches this size, the game ends after the last executed move.

Your score for each evaluation is the fraction of lights on at the moment the game ends.

To pass, your agent should achieve an average score of at least 60% across a range of scenarios.

Additionally, to pass evaluation, your agent must operate within the following limits:
- The plan_moves method must complete in no more than 10 seconds on average across evaluation scenarios. You are encouraged to track your time usage to return a valid answer within this time limit.  
- You may only import numpy, math, random, collections, time, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 25 KB.