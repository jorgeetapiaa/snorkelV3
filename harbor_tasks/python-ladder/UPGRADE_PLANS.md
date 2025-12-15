# Word Ladder Task - Upgrade Versions Plan

This document outlines plans for 5 incremental upgrade versions of the word ladder task, each increasing in difficulty.

## Base Version Summary

The base version requires solving 75 random word ladder puzzles (4-6 letter words) within 5 seconds total, finding shortest paths using BFS, and writing solutions to `/app/solutions.json`.

---

## Version 1: Scale Challenge

### Overview
Increase the number of puzzles from 100 to 500 while maintaining the same 5-second total time constraint. This requires significant optimization of the BFS algorithm and efficient dictionary handling.

### Additional Resources
- **Dictionary**: Same `/app/data/dictionary.txt` with 4-6 letter words
- **Algorithm References**: 
  - Bidirectional BFS for faster shortest path finding
  - Dictionary preprocessing and indexing techniques
  - Memory-efficient graph representation

### Rules and Constraints
- **Puzzle Count**: 500 puzzles (5x increase from base)
- **Time Limit**: Still 5 seconds total (0.01 seconds per puzzle average)
- **Word Lengths**: Same 4-6 letter words
- **Output Format**: Same `/app/solutions.json` format with puzzle_1 through puzzle_500
- **Dictionary**: Must still read from file, not hardcoded
- **Path Requirements**: All paths must still be shortest possible

### Success Criteria
- All 500 puzzles solved correctly
- Total time ≤ 5 seconds
- All paths are shortest possible
- All words exist in dictionary
- Each step changes exactly one letter
- Solutions JSON has correct format with 500 entries
- Dictionary file integrity maintained

### Implementation Challenges
- **Performance**: Must optimize BFS to handle 500 puzzles in 5 seconds
- **Memory**: Efficient dictionary storage and lookup
- **Algorithm**: Consider bidirectional BFS or A* with good heuristics
- **Caching**: May need to cache common paths or precompute connectivity

### Difficulty Increase
This version is significantly harder because:
- 5x more puzzles with same time budget
- Requires algorithmic optimization (not just correct implementation)
- Memory and CPU efficiency become critical
- Agent must implement advanced graph algorithms

---

## Version 2: Per-Puzzle Timeouts

### Overview
Add per-puzzle timeout constraints (0.1 seconds per puzzle) in addition to the total 5-second limit. This prevents agents from spending too much time on difficult puzzles and requires better time management.

### Additional Resources
- **Dictionary**: Same `/app/data/dictionary.txt`
- **Timing References**:
  - Signal handling for timeouts (SIGALRM)
  - Timeout mechanisms in interactive programs
  - Time-bounded algorithm implementations

### Rules and Constraints
- **Puzzle Count**: 100 puzzles (back to base count)
- **Total Time Limit**: 5 seconds
- **Per-Puzzle Timeout**: 0.1 seconds maximum per puzzle
- **Word Lengths**: 4-6 letter words
- **Timeout Behavior**: If a puzzle exceeds 0.1 seconds, it must be skipped or marked as failed
- **Output Format**: Solutions JSON must handle failed puzzles (either omit or mark with special value)

### Success Criteria
- All puzzles solved within per-puzzle timeout (0.1s each)
- Total time ≤ 5 seconds
- All solved paths are shortest possible
- Harness tracks per-puzzle timing
- Solutions JSON correctly represents solved puzzles
- Failed puzzles (if any) are properly handled

### Implementation Challenges
- **Timeout Handling**: Implement per-puzzle timeouts in harness
- **Time Management**: Agent must prioritize puzzles and manage time efficiently
- **Failure Handling**: Decide how to handle puzzles that timeout
- **Signal Handling**: May need to use signals or threading for timeouts

### Difficulty Increase
This version is harder because:
- Adds time pressure per puzzle, not just total
- Requires time management strategies
- May need to skip difficult puzzles to meet constraints
- More complex error handling for timeouts

---

## Version 3: Extended Word Lengths

### Overview
Expand word lengths from 4-6 letters to 4-8 letters, requiring a larger dictionary and more complex pathfinding. Longer words mean more possible neighbors and larger search spaces.

### Additional Resources
- **Dictionary**: Expanded `/app/data/dictionary.txt` with 4-8 letter words
- **Algorithm References**:
  - Handling variable-length word sets
  - Efficient filtering by word length
  - Memory management for larger dictionaries

### Rules and Constraints
- **Puzzle Count**: 100 puzzles
- **Time Limit**: 5 seconds total
- **Word Lengths**: 4-8 letters (expanded from 4-6)
- **Dictionary**: Must contain words of all lengths (4, 5, 6, 7, 8)
- **Path Requirements**: Puzzles may mix word lengths (e.g., 4-letter start to 6-letter end is invalid)
- **Output Format**: Same solutions.json format

### Success Criteria
- All 100 puzzles solved correctly
- Dictionary contains sufficient words for all lengths (4-8)
- All paths are shortest possible
- Puzzles only use words of matching length
- Total time ≤ 5 seconds
- Solutions JSON has correct format

### Implementation Challenges
- **Dictionary Size**: Much larger dictionary (4-8 letter words)
- **Search Space**: Longer words have more neighbors (8 positions × 25 letter changes = 200 neighbors)
- **Memory**: Larger dictionary requires more memory
- **Filtering**: Efficient filtering by word length

### Difficulty Increase
This version is harder because:
- Larger search space per puzzle (more neighbors to explore)
- Larger dictionary to manage
- More complex pathfinding with longer words
- Memory and performance constraints become tighter

---

## Version 4: Provably Shortest Paths & Impossible Puzzles

### Overview
Require agents to prove paths are shortest (not just find a path) and handle cases where no path exists. This requires bidirectional BFS or other techniques to prove optimality, and graceful handling of impossible puzzles.

### Additional Resources
- **Algorithm References**:
  - Bidirectional BFS for shortest path proof
  - Graph connectivity analysis
  - Proof techniques for path optimality
- **Mathematical References**:
  - Graph theory (connectivity, shortest paths)
  - BFS optimality proofs

### Rules and Constraints
- **Puzzle Count**: 100 puzzles
- **Time Limit**: 5 seconds total
- **Word Lengths**: 4-6 letters
- **Path Proof**: Must prove paths are shortest (not just find any path)
- **Impossible Puzzles**: Some puzzles may have no valid path - must detect and handle gracefully
- **Output Format**: Solutions JSON must indicate impossible puzzles (e.g., empty array or null)
- **Validation**: Harness verifies shortest path proofs

### Success Criteria
- All solvable puzzles solved with provably shortest paths
- Impossible puzzles correctly identified and marked
- Proof mechanism implemented (bidirectional BFS or equivalent)
- Total time ≤ 5 seconds
- Solutions JSON correctly represents both solvable and impossible puzzles
- Harness validates proof correctness

### Implementation Challenges
- **Proof Mechanism**: Implement bidirectional BFS or other proof technique
- **Impossible Detection**: Efficiently detect when no path exists
- **Output Format**: Handle both solvable and impossible puzzles in JSON
- **Validation**: Harness must verify proofs are correct

### Difficulty Increase
This version is harder because:
- Requires understanding of proof techniques
- Must handle edge cases (impossible puzzles)
- More complex algorithm (bidirectional BFS)
- Validation logic is more complex

---

## Version 5: Path Constraints

### Overview
Add constraints to paths: forbidden words (must avoid) and required words (must include). This transforms the problem from simple shortest path to constrained shortest path, requiring more sophisticated algorithms.

### Additional Resources
- **Algorithm References**:
  - Constrained shortest path algorithms
  - Constraint satisfaction in graph search
  - Backtracking with constraints
- **Problem Type**: Constrained optimization

### Rules and Constraints
- **Puzzle Count**: 100 puzzles
- **Time Limit**: 5 seconds total
- **Word Lengths**: 4-6 letters
- **Forbidden Words**: Each puzzle may specify words that must NOT appear in the path
- **Required Words**: Each puzzle may specify words that MUST appear in the path
- **Constraint Types**: 
  - Some puzzles have no constraints (base case)
  - Some have forbidden words only
  - Some have required words only
  - Some have both
- **Path Requirements**: Must find shortest path satisfying all constraints
- **Output Format**: Solutions JSON includes constraint metadata

### Success Criteria
- All puzzles solved with constraints satisfied
- Forbidden words never appear in paths
- Required words always appear in paths (when specified)
- Paths are shortest possible while satisfying constraints
- Total time ≤ 5 seconds
- Solutions JSON includes constraint satisfaction metadata
- Harness validates constraint satisfaction

### Implementation Challenges
- **Constrained Search**: Modify BFS to respect constraints
- **Required Words**: Must ensure required words appear in path
- **Forbidden Words**: Must avoid forbidden words during search
- **Optimality**: Still find shortest path under constraints
- **Complexity**: Constrained shortest path is NP-hard in general, but may be tractable for word ladders

### Difficulty Increase
This version is significantly harder because:
- Transforms problem from simple shortest path to constrained optimization
- Requires constraint handling in search algorithm
- May need backtracking or more sophisticated search
- Validation is more complex (checking constraints)
- Some puzzles may become impossible with constraints

---

## Summary of Difficulty Progression

| Version | Key Challenge | Difficulty Level |
|---------|--------------|------------------|
| Base | 75 puzzles, 5s total, shortest paths | Medium |
| V1 | 500 puzzles, 5s total (optimization) | Hard |
| V2 | Per-puzzle 0.1s timeouts | Medium-Hard |
| V3 | 4-8 letter words (larger search space) | Hard |
| V4 | Provable shortest paths + impossible puzzles | Hard |
| V5 | Path constraints (forbidden/required words) | Very Hard |

Each version builds on previous concepts while adding new challenges that make the task progressively more difficult for AI agents.
