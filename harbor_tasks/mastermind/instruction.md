Your task is to write a Python agent that plays Mastermind with additional challenges.

Save your solution as /app/output/mastermind_agent.py. This file should define a `MastermindAgent` class with the following methods:

1. `__init__(code, num_colors)`:
   - Initializes the agent for a new game.
   - Receives the agent's secret code and the number of colors available in the game.

2. `query()`:
   - Makes a query regarding the opponent's code.
   - Must return a tuple of integers in the range [0, num_colors) of the same length as your code, representing the query.

3. `query_result(feedback)`:
   - Receives feedback for your previous query.
   - The feedback is a tuple (black_pegs, white_pegs).
   - Black pegs indicate correct colors in correct positions.
   - White pegs indicate correct colors in wrong positions.
   - Feedback may not *always* be reliable (see below regarding the 'answer' option invoked up to once per game).

4. `respond(query)`:
   - Called when the opponent makes a query regarding your code.
   - Receives the opponent's query.
   - Can return one of the following:
     - ('update', idx, color): To change your code, replacing the peg at idx with the specified color.
     - ('answer', tuple): To answer the opponent's query with any tuple of two non-negative integers, which are not required to be accurate.
     - None: To automatically provide correct feedback.
   - Each of the 'answer' and 'update' options can be used at most once per game.

The game mechanics follow these additional rules:
- Each agent has a secret code with pegs selected independently at random from the available colors.
- Colors may be repeated in the code.
- The game continues until one agent correctly guesses the other's code (all black pegs).
- The player who guesses the opponent's code first wins.

Your agent will be evaluated against multiple randomly generated codes with these additional challenges. To pass, your agent must win at least 70% of games across all scenarios.

Additionally, to pass evaluation, your agent must yield valid responses to all function calls and operate within the following limits:
- The latency of all calls to your methods must be no more than 5 milliseconds on average across evaluation scenarios.
- You may only import numpy, math, random, collections, time, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 25 KB.

Effective strategies may include implementing an approach to maximize information gain, maintaining a set of all possible codes and eliminating inconsistent ones after each guess, and strategically determining when to update your code or respond strategically to a query, along with figuring out at which point an opponent may have used these options.