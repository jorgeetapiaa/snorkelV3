Your task is to write a Python agent that plays Bonus-Go.

Save your solution as /app/output/bonus_go_agent.py. This file should define a `BonusGoAgent` class with an `__init__(board_size, bonus_cells, bonus_amount, player)` method and a `choose_move(board)` method.

The `__init__` method receives four arguments:
- board_size: An integer representing the size of the square board (7×7 to 9×9).
- bonus_cells: A list of tuples (row, col) with zero-indexed integers indicating the coordinates of the bonus cells.
- bonus_amount: An integer representing the value of each bonus cell.
- player: An integer where 1 represents playing as black and -1 represents playing as white.

The `choose_move` method receives one argument:
- board: A list of lists where 0 indicates an empty position, 1 indicates a black stone, and -1 indicates a white stone.

This method must return either a tuple (row, col) representing the coordinates of your move or (-1, -1) to pass.

The game mechanics follow standard Go rules with these modifications:
- The board size varies from 7×7 to 9×9.
- An even number of cells are designated as bonus cells with coordinates provided during class initialization.
- Bonus cells occupied by your stones at the end of the game have a value equal to the bonus_amount.

Go rules include:
- Players alternate placing stones.
- A group of stones of the same color is captured when it has no liberties (adjacent empty points).
- The superko rule prevents making a move that, after any captures are applied, would return the board to the state it was in at any prior point in the same game.
- Placing a stone that would immediately be captured without capturing any opponent stones is not allowed.
- The game ends when both players pass consecutively.
- Final score is calculated as the number of controlled squares plus captured stones, applying the bonus_amount for each bonus cell within your control, that is with one of your stones on it or within empty territory surrounded by your stones. A standard komi of 5.5 points is added to the score of the second player.

Your agent will be evaluated against a basic heuristic opponent on various board sizes with different bonus cell configurations. To pass, your agent must win at least 60% of games and make only legal and valid moves during all games.

In order to ensure you make only legal moves, without repeating board states, you may strongly consider tracking a set of hashes of all prior board states, e.g. ```tuple(tuple(int(x) for x in row) for row in board)``` with the position of all stones after any captures made. When considering moves you might simulate the captures that occur as a result, and always ensure that the hash of all stones on the board is unique when compared with prior hashes from the same game, avoiding all moves whose resulting board state matches a prior hash. 

Any game that includes an illegal move such as superko violation results in not passing evaluation, regardless of win rate.

Any game that reaches 300 moves will automatically end and be scored as it stands.

Additionally, to pass evaluation, your agent must operate within the following limits:
- The choose_move method must complete in no more than 10 milliseconds on average across evaluation scenarios.
- You may only import numpy, math, random, collections, time, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 40 KB.

In order to achieve a strong win rate while making only legal moves, you might consider evaluating all empty locations each turn and simulating placing a stone there, in order to eliminate moves that lead to immediate capture of the stone or match a hash of all stones on any prior boards. You might consider scoring all resulting legal moves with a heuristic that heavily rewards capturing stones and occupying bonus cells and maximizes liberties while strongly penalizing creating groups with only one liberty, and then favoring moves with the highest resulting scores and passing when no legal move improves your position.