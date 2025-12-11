Your task is to implement a Python function that finds all possible digit assignments for each character in a arithmetic puzzle for multiple arithmetic operations.

This puzzle is an equation where letters represent digits. Your function must check all four arithmetic operations (addition, subtraction, multiplication, and division) and determine, for each operation, which digits each character can map to across all valid solutions for that operation.


**Rules:**
1. Each character (letter) must be decoded as exactly one digit (0-9).
2. No two different characters can map to the same digit.
3. Each word in `words` and the `result` word are decoded as numbers without leading zeros. This means:
   - The first character of each word cannot be mapped to 0. This applies to all words, including single-character words (a single-character word cannot map to 0).
   - All other characters (i.e., characters that are not the first character of any word) can be mapped to any digit 0-9.
4. The function must check all four arithmetic operations:
   - **Addition**: The sum of all words equals the result
   - **Subtraction**: The sum of the first word minus the sum of remaining words equals the result.
   - **Multiplication**: The product of all words equals the result
   - **Division**: The first word divided by the product of remaining words equals the result exactly, with no remainder (truncate if needed)

**Output Requirements:**
- You must create a Python solver script at `/app/output/word_puzzle_solver.py` that reads test cases from `/app/data/data.json`
- The solver must process ALL test cases from the data file and write results to `/app/output/solutions.json`
- The output JSON file must contain a JSON object where each top-level key is a problem ID (as a string, e.g., "1", "2", "3", etc.)
- Each problem ID maps to an object with four keys: "add", "subtract", "multiply", and "divide"
- Each operation's value is a dictionary where each key is a character and each value is a sorted list (ascending order) of all possible digits that character can map to across all valid solutions for that operation.
- The JSON file must be properly formatted with indentation for readability.
- Character keys within each operation must be sorted alphabetically.
- Digit arrays must be sorted in ascending order.
- If an operation has no solutions, its value must be an empty dictionary `{}`.
- Problem IDs must be sorted numerically (as strings: "1", "2", "3", etc.)

**Constraints:**

- All words and result contain only uppercase English letters (A-Z).

**Examples:**

Example:
For test cases in data.json, the output JSON structure must be:
```json
{
  "1": {
    "add": {"D": [7], "E": [5], "M": [1], "N": [6], "O": [0], "R": [8], "S": [9], "Y": [2]},
    "subtract": {},
    "multiply": {},
    "divide": {}
  },
  "2": {
    "add": {...},
    "subtract": {...},
    "multiply": {...},
    "divide": {...}
  },
  "7": {
    "add": {"F": [1], "O": [0,3], "R": [4], "T": [2], "U": [1,6,8], "W": [3]},
    "subtract": {},
    "multiply": {"F": [1], "O": [0,3], "R": [4], "T": [2], "U": [1,6,8], "W": [3]},
    "divide": {}
  }
}
```
Note: Each problem ID from data.json must have an entry with all four operation keys.

**Input Format:**
- Test cases are provided in `/app/data/data.json` as a JSON file containing a list of test cases
- Each test case has an "id", "words" (list of strings), and "result" (string)
- Your solver script must read this file, process ALL test cases, and write the results to `/app/output/solutions.json`
- The output must include solutions for every test case ID found in the input file


**Implementation Constraints:**
- You may not use external libraries beyond the Python standard library unless explicitly allowed.
- Your solver script (`/app/output/word_puzzle_solver.py`) must be self-contained and executable.
- You must ensure the `/app/output/` directory exists before writing the JSON file.
- The solver script must read test cases from `/app/data/data.json` and write results to `/app/output/solutions.json`

**Success Criteria:**
Your solution will be evaluated on a set of test cases covering various puzzle configurations, including:
- Puzzles solvable for each operation type (addition, subtraction, multiplication, division)
- Puzzles unsolvable for certain operations
