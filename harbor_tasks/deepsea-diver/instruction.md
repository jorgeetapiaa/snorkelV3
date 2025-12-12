Your task is to write a Python agent that navigates a deep sea environment to collect coins while managing air supply and avoiding hazards.

Save your solution as `/app/output/diver_agent.py`. This file should implement a `DiverAgent` class with an `__init__` method that receives (target, visibility) and `move` method that receives (visible_objects, position, air_remaining, time_remaining).

The `__init__` arguments include:
 - `target` is a tuple `(x, y, 0)` specifying the coordinates the diver must reach by the end of the scenario 
 - `visibility` is the Manhattan distance at which objects become visible 

The `move` arguments are:
 - `visible_objects` is a list of tuples `(x, y, z, object_type)` for all objects within a Manhattan distance of `visibility` from the diver, where `object_type` is one of: -1 for a starfish or 1-9 representing that number of coins.
 - `position` is a tuple `(x, y, z)` of the diver's current coordinates, starting from (0, 0, 0).
 - `air_remaining` is the number of seconds of air remaining before the diver must surface
 - `time_remaining` is the number of seconds remaining to complete the scenario
 
The `move` method should return a tuple `(dx, dy, dz)` where each component is a native Python integer in {-1, 0, 1}, where:
 - Exactly one or two components must be non-zero, with no non-moves such as (0, 0, 0) or diagonal movement across all three dimensions.
 - Each move action takes one second, while each second underwater decrements `air_remaining` by one.

Deepsea game mechanics include:
 - All coordinates are in the water, with z no greater than 0, where z = 0 represents the surface and negative z values are underwater.
 - All valid locations have a non-negative x coordinate.
 - The diver travels one unit per second in each non-zero direction of the returned move, for a total Manhattan distance of 1-2 units per second.
 - The diver must return to the surface before `air_remaining` reaches zero.
 - The diver must reach the target within the specified time limit in `time_remaining`, or receive a score of zero for the scenario.
 - While on the surface, the diver is able to breathe while `air_remaining` increases by 5 units per turn up to maximum value of 100. 
 - Each scenario must be completed by reaching the specified final coordinates.
 - Coins are collected instantly when the diver moves into their location.
 - Any scenarios where the diver runs out of air, or does not reach the target in time, yield a score of zero.

Starfish have the following properties:
 - Starfish move toward the diver when within 10 Manhattan distance units, and otherwise move at random; when moving, they advance one unit along a single axis per turn, selecting the axis that has the longest distance to the diver when in range; starfish have an 80% probability of moving during a turn.
 - Colliding with a starfish freezes the diver for 10 seconds; the diver cannot move and air continues to deplete. Collisions are evaluated after both the diver and starfish have completed their moves for the time step.

To pass, your agent must:
 - Select only valid options at each timestamp.
 - Achieve an average efficiency score of at least 0.35 across scenarios, where the efficiency score for each scenario is calculated as the total number of coins collected divided by total time elapsed, or zero for scenarios not completed successfully, and then normalized by multiplying by the average distance from each coin to its nearest neighboring coin.

Additionally, to pass evaluation, your agent must operate within the following limits:
 - The `move()` method must complete in no more than 1 millisecond on average
 - You may only import `numpy`, `math`, `random`, `typing`, `collections`, `time`, `__future__`, and `itertools`. Any form of other imports, input/output including use of `print`, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
 - The maximum size of the solution file is 25 KB.

Effective strategies may include balancing coin collection with making progress toward the target, planning efficient paths between dives, and avoiding starfish while maximizing coin collection. Consider that the limited visibility requires memory of previously seen areas and prediction of starfish movements, while latency considerations may favor considering only nearby objects along with the overall trajectory toward the target, while using proper caching and planning for multiple future timestamps.

The evaluation harness will generate scenarios in which a time‑aware policy that uses two‑axis moves and switches from coin‑collecting to a direct sprint when time_remaining is tight can reliably achieve a mean normalized efficiency of at least 0.35, and your agent will be judged against this threshold.