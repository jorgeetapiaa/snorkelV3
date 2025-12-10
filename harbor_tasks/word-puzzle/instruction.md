Your task is to implement a Python function that finds all possible digit assignments for each character in a arithmetic puzzle for multiple arithmetic operations.

This puzzle is an equation where letters represent digits. Your function must check all four arithmetic operations (addition, subtraction, multiplication, and division) and determine, for each operation, which digits each character can map to across all valid solutions for that operation.


**Rules:**
1. Each character (letter) must be decoded as exactly one digit (0-9).
2. No two different characters can map to the same digit.
3. Each word in `words` and the `result` word are decoded as numbers without leading zeros. This means:
   - The first character of each word cannot be mapped to 0.
   - All other characters can be mapped to any digit 0-9.
4. The function must check all four arithmetic operations:
   - **Addition**: The sum of all words equals the result
   - **Subtraction**: The sum of the first word minus the sum of remaining words equals the result.
   - **Multiplication**: The product of all words equals the result
   - **Division**: The first word divided by the product of remaining words equals the result exactly, with no remainder (truncate if needed)

**Output Requirements:**
- You must produce a JSON object with four keys: "add", "subtract", "multiply", and "divide" for each problem "id"
- Each operation's value is a dictionary where each key is a character and each value is a sorted list (ascending order) of all possible digits that character can map to across all valid solutions for that operation.
- The JSON file must be properly formatted with indentation for readability.
- Character keys within each operation should be sorted alphabetically.
- Digit arrays must be sorted in ascending order.
- If an operation has no solutions, its value should be an empty dictionary `{}`.

**Constraints:**

- All words and result contain only uppercase English letters (A-Z).

**Examples:**

Example 1:
```python
words = ["TWO", "TWO"]
result = "FOUR"
# "id":1 
#{
# {
#   "add": {"F": [1], "O": [0,3], "R": [4], "T": [2], "U": [1,6,8], "W": [3]},
#   "subtract": {},
#   "multiply": {"F": [1], "O": [0,3], "R": [4], "T": [2], "U": [1,6,8], "W": [3]},
#   "divide": {}
# }
#}
```

**Input Format:**
Your function will be called directly with test cases. The test harness will import your function and call it with various inputs matching the constraints specified above.


**Implementation Constraints:**
- You may not use external libraries beyond the Python standard library unless explicitly allowed.
- Your solution file must be self-contained and executable.
- You must ensure the `/app/output/` directory exists before writing the JSON file.

**Success Criteria:**
Your solution will be evaluated on a set of test cases covering various puzzle configurations, including:
- Puzzles solvable for each operation type (addition, subtraction, multiplication, division)
- Puzzles unsolvable for certain operations
