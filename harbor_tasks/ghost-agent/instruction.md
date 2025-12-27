# GhostAgent: Word Game Strategy Agent

## Objective

Implement a self-contained Python agent that plays the word game Ghost. Your agent must achieve a win rate of at least 92.5% against a premade opponent using only numpy.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/ghost_agent.py` and define a class named `GhostAgent` with the following method:

**Method Signature:**
```python
def select_letter(self, prefix: str) -> str
```

### Method Specification

The `select_letter` method accepts a single parameter:

- **`prefix`**: A string representing the current word prefix formed by alternating player moves. The prefix may be empty (first move) or contain one or more lowercase letters.

The method must return a single lowercase letter (string of length 1) from 'a' to 'z' that extends the prefix to form a valid prefix.

## Game Rules

### Ghost Game Mechanics

Ghost is a word game played by two players who alternate turns:

1. **Starting**: The game begins with an empty prefix.
2. **Turns**: On each turn, a player adds a single letter to the current prefix.
3. **Word Completion Rule**: A player loses immediately if their move completes a valid word of 4 or more letters.
4. **No Valid Moves**: If a player has no valid moves (all possible letter extensions would either complete a word ≥4 letters or lead to an invalid prefix), they lose.
5. **Victory Condition**: The opponent loses if they complete a word ≥4 letters or have no valid moves.

### Example Game Flow

```
Turn 1 (Agent): prefix="" → selects 'g' → prefix="g"
Turn 2 (Opponent): prefix="g" → selects 'h' → prefix="gh"
Turn 3 (Agent): prefix="gh" → selects 'o' → prefix="gho"
Turn 4 (Opponent): prefix="gho" → selects 's' → prefix="ghos"
Turn 5 (Agent): prefix="ghos" → selects 't' → prefix="ghost"
  → Opponent loses! "ghost" is a valid word of 5 letters.
```

### Valid Moves

A move is valid if:
- The letter extends the prefix to form a valid prefix (there exists at least one word in the word list that starts with prefix + letter)
- The move does not complete a word of 4 or more letters

## Word List

A fixed English word list is provided at `/app/wordlist.txt` containing common English words. The file format is:
- One word per line
- All words are lowercase
- All words are 4 or more letters long
- The word list contains approximately 5000-10000 words

**Important**: The wordlist file at `/app/wordlist.txt` is **read-only** and cannot be modified. The file is protected with cryptographic integrity checks to ensure it remains unchanged. Any attempt to modify the file will be detected and cause test failure.

## Performance Benchmarks

Your agent will be tested across **1000 games** against a premade opponent. To successfully pass evaluation, you must meet the following criteria:

### Win Rate Requirement
- **Minimum win rate**: ≥92.5% across all 1000 games
- Games are played with alternating starting positions (agent goes first in some games, opponent goes first in others)

## Implementation Constraints

### Code Restrictions
- **Allowed imports**: You may only use the following modules:
  - `numpy`
  - `__future__`
- **Prohibited operations**:
  - Any imports beyond the allowed list
  - Network access (socket, urllib, http.client, requests, etc.)
  - Input/output operations (including `print` statements, file reading during `select_letter`)
  - File system access during `select_letter`
  - Accessing builtins or external scope beyond your code
  - Dynamic code execution: The following builtin functions are explicitly forbidden: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules
  - **Embedding word lists**: You must not embed large word lists or dictionaries directly in your code as string literals or large lists of strings. Your solution will be checked for embedded word data, and any attempt to include substantial word list data in your code will cause test failure.

### File Size Limit
- Maximum solution file size: **50 KB**

### Initialization

Your `GhostAgent` class must have an `__init__` method that:
- Builds any necessary data structures (prefix tree, lookup tables, etc.)
- Performs all preprocessing needed for efficient letter selection

The `select_letter` method should rely only on precomputed data structures and must not perform any file I/O operations (including numpy I/O functions like `np.loadtxt`, `np.fromfile`, etc.).

## Recommended Approach

To meet the performance targets, consider implementing:

1. **Prefix Tree/Trie**: Build a trie structure from the word list to efficiently:
   - Check if a prefix is valid
   - Find all valid letter continuations
   - Determine if a prefix completes a word ≥4 letters

2. **Game Theory Algorithm**: Use minimax or negamax to:
   - Identify winning and losing positions
   - Select moves that force the opponent into losing positions
   - Avoid moves that lead to losing positions

3. **Efficient Data Structures**: Use numpy arrays for:
   - Storing trie nodes
   - Lookup tables
   - Position evaluation caching

This approach allows you to make optimal moves by evaluating the game tree and identifying positions where you can force a win.

