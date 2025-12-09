Your task is to write a Python agent that plays Battleship.

Save your solution as /app/output/battleship_agent.py. This file should define a `BattleshipAgent` class containing a `place_ships(rows, cols)` method and a `target(board)` method.

The `place_ships` method receives two arguments:
- rows: An integer representing the number of rows on the board.
- cols: An integer representing the number of columns on the board.

This method must return a list of tuples, where each tuple represents a ship with format: (length, start_row, start_col, orientation), where orientation is either 'H' for horizontal or 'V' for vertical, and all placements are fully within the board. When placing ships, you must treat all 8 neighbors of every ship cell as forbidden for any other ship, so that no ship cell is ever orthogonally or diagonally adjacent to any other ship cell.

The `target` method receives one argument:
- board: A list of lists of integers including all information from preceding turns, where 0 indicates a wide miss, the values 1 to 5 indicate a near-miss where the closest ship is located this number of Manhattan units from the location, for example a value of 3 indicates that the closest ship cell is 3 Manhattan units from this location, while -1 indicates unknown, and 100 indicates a hit.

This method must return a tuple (row, col) representing valid zero-indexed coordinates of your next target.

The game mechanics follow these rules:
- The board contains 5 one unit wide ships with lengths 5, 4, 3, 3, and 2.
- Ships are placed horizontally or vertically with no overlap and no adjacency (including diagonal).
- Players take turns targeting coordinates.
- The game ends when all of any player's ships are sunk.

Your agent will be evaluated against a baseline opponent. To pass, your agent must win at least 65% of games across all scenarios, with wins determined by sinking all opponent ships.

Additionally, to pass evaluation, your agent must operate within the following limits:
- Both methods must complete in no more than 5 milliseconds on average across evaluation scenarios.
- You may only import numpy, math, random, collections, time, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 25 KB.

In order to achieve the win rate target, you might consider determining which cells cannot contain ships, enumerating possible ship placements that are consistent with all known information, and targeting locations that contain ships in the largest number of such valid arrangements.