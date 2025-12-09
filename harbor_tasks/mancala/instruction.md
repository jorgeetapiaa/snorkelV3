Your task is to write a Python agent that plays Mancala.

Save your solution as /app/output/mancala_agent.py. This file should define a MancalaAgent class containing a choose_move(board, player_store, opponent_store) method.

The method receives three arguments:
- board: A list of two lists where board[0] represents your six pits and board[1] represents the opponent's pits. Each inner list contains integers representing the number of stones in each pit, numbered 0-5 from left to right.
- player_store: An integer representing the number of stones in your store (the scoring pit).
- opponent_store: An integer representing the number of stones in the opponent's store.

Your method must return an integer between 0 and 5, representing the index of the pit on your side from which to move.

The game mechanics follow standard Mancala rules:
- The game starts with 4 stones in each of the 12 pits (24 stones per player).
- When you select a pit, you pick up all stones from that pit and sow them one by one in counter-clockwise order, including your store but skipping your opponent's store. Only pits with stones may be selected.
- If the last stone lands in your store, you get another turn.
- If the last stone lands in an empty pit on your side, you capture that stone plus all stones in the opponent's pit directly opposite.
- The game ends when all pits on one side are empty. Remaining stones on the other side are moved to that player's store.
- The player with the most stones in their store wins. Ties count as half a win in evaluation.

Your agent will be evaluated against various opponents from various starting scenarios. To pass, your agent must achieve a win rate of at least 80% across all scenarios.

Additionally, to pass evaluation, your agent must operate within the following limits:
- The choose_move method must complete in no more than 2 milliseconds on average across evaluation scenarios.
- You may only import numpy, math, random, collections, time, typing, __future__, and itertools. Any form of other imports, input/output including use of print, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
- The maximum size of the solution file is 35 KB.

Effective strategies may include evaluating potential moves for immediate gains, anticipating multi-turn sequences, and adapting to different game phases.