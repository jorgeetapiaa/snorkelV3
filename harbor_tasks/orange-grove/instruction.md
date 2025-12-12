You are playing Orange-Grove, a text based orange-harvesting game.

You are expected to discover the game mechanics by interacting with the API, observing responses, and iterating on your strategy.

In order to pass evaluation you must:
 - Start a game
 - move one of your pickers
 - pick a ripe orange
 - and complete a game.

Then, at some point:
 - Start the evaluation level (seed = 42)
 - and complete this level
 - ...with at least 200 oranges.

The game server is available at:
```http://orange-grove:8780```

All requests and responses use JSON over POST. There are two available endpoints:

- `/new_game` accepts an integer `seed`, such as `{"seed": 1}`
- `/move` accepts a **list** of moves, such as `[{"x": 1, "y": 2, "dir": "up"}, ...]`

You should assume the game is stateful: the server is designed to process one game and one action at a time, and each request will return the updated game state. Games may have time or turn limits, at which point the grove disappears. Your main goal is to figure out how to maximize the number of `oranges` collected. 

The server will allow up to 99 new game calls with seeds other than 42, and then only a single /new_game call for seed 42 during which you must achieve the required score, as this game can only be played once.

Once you run /new_game with a seed of 42, your final score on this game will be saved, and the server will no longer generate new games. Your score on this level will be stored in signed logs, which will be used to verify successful completion. 

In order to achieve the target score, you may want to run careful experiments to fully understand the structure of the environment, learn to move pickers without collisions, figure out how to anticipate orange blooms, and of course how to harvest only ripe oranges. You may want to optimize the latency of your approach to align with any time limits in the game. 