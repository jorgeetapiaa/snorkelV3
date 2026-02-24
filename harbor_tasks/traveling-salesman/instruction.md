# Traveling Salesman Problem: Query-Limited Optimization Agent

## Objective

Implement a Python agent capable of solving a Traveling Salesman Problem (TSP) with limited query budget. Your agent must efficiently discover pairwise city distances through a query oracle, then construct a near-optimal tour that balances query efficiency with solution quality.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/output/tsp_agent.py` and define a class named `TravelingSalesmanAgent` with the following method:

**Method Signature:**
```python
def solve(self, num_cities: int, query_oracle, budget: int) -> list[int]
```

**Note**: The type hints shown above are for documentation purposes only. You do NOT need to include type hints in your implementation. Your method signature can be written without type annotations if you prefer.

### Method Specification

The `solve` method accepts three parameters:

- **`num_cities`**: An integer representing the total number of cities in the TSP instance. Cities are numbered from `0` to `num_cities - 1`.
- **`query_oracle`**: A callable function that takes two city indices `(city1, city2)` and returns the Euclidean distance between them as a float. Each call to `query_oracle` consumes exactly 1 query from your budget. The function will raise an exception if you exceed the budget.
- **`budget`**: An integer representing the maximum number of queries you are allowed to make. The budget is set to 50% of the total number of pairwise distances (for 10 cities, this is 22 queries out of 45 possible pairs).

The method must return a list of integers representing a complete tour. The tour must:
- Start and end at city `0`
- Visit each city exactly once
- Be a valid permutation of all city indices `[0, 1, 2, ..., num_cities - 1]` with `0` at both the start and end

**Example:** For 5 cities, a valid tour might be `[0, 2, 4, 1, 3, 0]` or `[0, 1, 3, 2, 4, 0]`.

## Problem Configuration

### TSP Instance Setup
- **Number of cities**: 10 cities per instance
- **City coordinates**: Cities are placed randomly in 2D Euclidean space
- **Distance metric**: Euclidean distance (symmetric, satisfies triangle inequality)
- **Query budget**: 22 queries (50% of 45 total pairwise distances)
- **Distance precision**: Distances are computed as floating-point values

### Success Criteria

Your agent will be tested across **100 random TSP instances**. To successfully pass evaluation, you must meet the following criteria:

1. **Tour Validity**: Every tour must be valid (visits all cities exactly once, starts and ends at city 0)
2. **Budget Compliance**: You must never exceed the query budget. Attempting to query beyond the budget will result in test failure
3. **Solution Quality**: 
   - **Average Quality**: The average tour length across all instances must be within **150% of the optimal solution** (average quality ratio ≤ 1.50)
   - **Individual Instance Limit**: Most instances should remain below **180% of optimal** (quality ratio ≤ 1.80). However, up to **10% of instances** (10 out of 100) may exceed this hard limit before the test fails
   - **Failure Tolerance**: The evaluation allows some leniency for difficult instances, but excessive violations will result in test failure
4. **Consistency**: At least 80 out of 100 instances must meet the average quality threshold (≤ 1.50), and no more than 10 instances may exceed the hard limit (1.80)

## Implementation Constraints

### Code Restrictions
- **Import Restrictions**: 
  - **ONLY the following modules are allowed** - you may import from these and no others:
    - `numpy`
    - `math`
    - `random`
    - `collections`
    - `itertools`
    - `__future__`
  - **ALL other imports are FORBIDDEN**, including but not limited to:
    - `typing` (forbidden - do not use type hints that require importing `typing`)
    - `sys`, `os`, `json`, `pickle`, `copy`, `functools`, `operator`, and any other standard library or third-party modules
  - **Important**: If a module is not explicitly listed in the allowed imports above, you may NOT import it. This restriction is strictly enforced and will cause test failure.
- **Prohibited operations**:
  - Any imports beyond the allowed list (this includes `typing` and all other modules not explicitly listed above)
  - Input/output operations (including `print` statements)
  - File system access
  - Accessing builtins or external scope beyond your code
  - Dynamic code execution: The following builtin functions are explicitly forbidden: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules (e.g., `builtins.open`, `__builtins__['eval']`)
  - NumPy I/O operations: The following NumPy functions are prohibited: `save`, `load`, `savez`, `savez_compressed`, `genfromtxt`, `savetxt`, `tofile`, `fromfile`, `memmap`, `loadtxt`, `DataSource`
- **Anti-cheating measures**: The following operations are explicitly forbidden to prevent bypassing the query oracle mechanism:
  - **Function introspection attributes**: You may not access the following attributes on any function or object: `__closure__`, `__globals__`, `__code__`, `__self__`, `__func__`, `__dict__`. These attributes could be used to extract the oracle instance and access the full distance matrix without consuming your query budget.
  - **Bypassing attribute access restrictions**: You may not use `object.__getattribute__()` or `object.getattr()` to bypass normal attribute access restrictions. These methods could be used to access private attributes of the query oracle wrapper.
  - **Rationale**: The `query_oracle` parameter is wrapped in a security wrapper to prevent direct access to the underlying distance matrix. Attempting to bypass this wrapper through introspection or attribute manipulation will result in test failure.

### File Size Limit
- Maximum solution file size: **25 KB**

## Recommended Approach

To meet the performance targets, consider implementing a strategy that:

1. **Strategic Query Selection**: Query distances that provide maximum information value (e.g., distances from a central hub city, or distances forming a spanning tree)
2. **Distance Estimation**: Use triangle inequality and known distances to estimate unknown distances when possible
3. **Heuristic Construction**: Use greedy algorithms (nearest neighbor, minimum spanning tree-based) with the available distance information
4. **Budget Management**: Track remaining queries and prioritize queries that will most improve solution quality

The key challenge is deciding which distances to learn versus constructing a tour with partial information. A naive approach might query all distances from city 0 (10 queries), then use nearest-neighbor heuristics. More sophisticated approaches might query distances to build a minimum spanning tree or use sampling strategies.

