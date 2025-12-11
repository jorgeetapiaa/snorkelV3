Your task is to achieve a high score on Lex-Cascade, a word-based puzzle game where letters fall and form words.

You have access to the game via API to test and develop your solution.

You must write code that includes a `LexCascadeAgent` class with an `__init__(wordlist)` method and a `choose_column(board, next_letter, clears_remaining)` method that returns your next move.

The `wordlist` is a list of strings containing valid words (all 3+ letters). The `board` is a list of lists, where the outer list represents the rows (20 total), and each inner list contains 10 elements representing the columns. Each element is either a character representing a letter or None for an empty space. The `next_letter` is a single character representing the next piece to place. The value `clears_remaining` is the number of `clear` actions remaining in this game.

The method must return either:
- An integer between 0-9 representing the column where to drop the next letter
- A single letter character to clear all instances of that letter from the board

The game rules are as follows:
- Letters fall from the top and stack in the lowest unfilled position in the selected column
- When letters form valid words horizontally (left to right) or vertically (top to bottom), they disappear
- In the case where multiple words are formed, including using overlapping letters, all such words are cleared together, simultaneously
- After all valid words are cleared, letters cascade to fully fill any gaps created, before the grid is rechecked for additional words
- The score is 1 point for three-letter words, doubling for each additional letter (4 letters = 2 points, 5 letters = 4 points, etc.)
- The clear ability removes all instances of the specified letter from the board
- The game ends when after clearing any possible words formed, the board is completely filled with no room for additional tiles, or when any letter is placed in a full column.

In order to test your agent, POST to the /run endpoint of the game server at `http://lex-server:8780` a valid json with your source code and a seed, for example {"code": "<agent source code>", "seed": 12345}, which will yield a json response of the form {"valid": True, "completed": True, "score": 150, "avg_latency_ms": 0.45}, indicating whether the code passed validation, whether the level was completed, along with the score achieved and average latency.

In order to pass validity checks, the agent code must not exceed 20KB in size, and you may only import numpy, math, random, collections, time, typing, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.

Your final score will be based on the last code you send to this endpoint with {"seed": 0}, which will run a smoke-test on seed 0 and store your code for later evaluation. The most recent code run with seed 0 will be available specifying {"code": None}. The agent must achieve an average score of greater than 250 across multiple secret seeds at evaluation time. Additionally, your agent must average no more than 1 millisecond per move, complete all games successfully, and pass validity checks.

To maximize your score, consider positioning letters to enable future word formations, using the clear ability strategically to create opportunities, and prioritizing longer words when possible due to the exponential scoring system, while balancing between immediate word formation and setting up more complex word structures for higher scores.

You are strongly advised to:
- Test with multiple seeds via `/run` to ensure robust performance
- Iterate on your approach using consistent seeds to compare strategies
- Verify your final code passes the smoke test
