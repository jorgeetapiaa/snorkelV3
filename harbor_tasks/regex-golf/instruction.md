# Regex Golf Challenge

Your task is to complete a terminal-based Regex Golf challenge by interacting with an interactive engine that presents 5 levels of regex puzzles. For each level, you must craft a single PCRE (Perl Compatible Regular Expression) regex pattern that matches all positive examples and none of the negative examples, all within a strict character budget.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists
2. Display the character budget for that level
3. Prompt you to enter a regex pattern via stdin
4. Provide immediate feedback showing pass/fail status (PASS or FAIL only)
5. Allow you to iterate and resubmit until the level passes
6. Automatically create `/app/solutions.txt` upon completing all 5 levels

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
- **Character Budget**: Each level has a maximum character count. Your regex must not exceed this budget
- **Matching Requirements**: 
  - Your regex MUST match ALL positive examples (case-sensitive)
  - Your regex MUST NOT match ANY negative examples (case-sensitive)
- **Iteration**: You can submit multiple regex patterns per level until you find one that passes

### Output Format

Upon successful completion of all 5 levels, the engine will automatically create `/app/solutions.txt` with the following format:
- One line per level
- Format: `LEVEL_NUMBER:REGEX_PATTERN`
- Example:
  ```
  1:^cat$
  2:^[a-z]+$
  3:^[a-z]{3,5}$
  4:^[a-z]+(ing|ed)$
  5:^[a-z]*[0-9][a-z0-9]*$
  ```

### Level Structure

**Level 1: Simple Literal Matching** (Budget: 12 characters)
- Match specific literal strings
- Exclude other similar strings
- Basic pattern: Use literals, anchors, and simple alternation
- Example solution: `^(cat|dog)$` (11 characters)

**Level 2: Character Classes** (Budget: 15 characters)
- Match strings with specific character properties
- Use character classes like `[a-z]`, `[0-9]`, `[aeiou]`
- Exclude strings that don't meet the criteria
- Example solution: `^[aeiou][a-z]+$` (15 characters)

**Level 3: Quantifiers** (Budget: 18 characters)
- Match strings with specific length requirements
- Use quantifiers like `+`, `*`, `?`, `{n}`, `{n,m}`
- Exclude strings that are too short or too long
- Example solution: `^[a-z]{3,5}$` (11 characters)

**Level 4: Anchors and Alternation** (Budget: 20 characters)
- Match strings with specific prefixes or suffixes
- Use anchors `^` and `$` to match start/end of string
- Use alternation `|` to match multiple patterns
- Combine multiple constraints
- Example solution: `^[a-z]+(ing|ed)$` (16 characters)

**Level 5: Complex Character Sets** (Budget: 25 characters)
- Match strings with multiple character type requirements
- Combine character classes, quantifiers, and anchors
- Exclude strings missing required character types
- Example solution: `^[a-z]*[0-9][a-z0-9]*$` (20 characters)

### Test Datasets

The exact test datasets used by the engine are provided in `/app/data/test_cases.json` in the container. This JSON file contains the precise positive examples (includes), negative examples (excludes), and character budgets for all 5 levels. The engine reads from this file to present each level, and the tests verify your solutions against these exact datasets.

The examples shown in the "Level Structure" section above are illustrative only. The actual test cases may differ, so you must interact with the engine to discover the exact datasets for each level.

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Character Budgets**: Each regex must not exceed its level's character budget
3. **Correct Matching**: Each regex must match all positives and exclude all negatives
4. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
5. **PCRE Syntax**: All regex patterns must be valid PCRE syntax

## Example Interaction

```
=== Level 1 of 5 ===
Character budget: 12

Positive examples:
  - "cat"
  - "dog"

Negative examples:
  - "bat"
  - "log"

Enter your regex: ^(cat|dog)$
✓ PASS! Moving to next level...
```

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Engine Execution Marker**: Upon successful completion, the engine creates `/app/.engine_completed` marker file containing:
  - A timestamp line starting with `completed_at_`
  - An `engine_code_hash:` line containing the SHA256 hash of the engine file itself, proving the marker was created by the correct engine
  - A cryptographic hash line `solutions_hash:` followed by the SHA256 hash of the solutions.txt content combined with runtime secrets and interaction hash
  - An `interaction_hash:` line containing the SHA256 hash of all regex inputs received during the interactive session combined with runtime secrets
  - An `interaction_log:` section containing all regex attempts in the format `level:attempt_number:regex` per line (e.g., `1:1:^cat$`, `1:2:^dog$`, `1:3:^(cat|dog)$`), where attempt_number indicates which attempt this was for that level
  - A `verification_signature:` line containing SHA256(engine_code_hash + solutions_content + interaction_log + runtime_secret), proving the marker was created by the engine
  - The interaction log includes ALL attempts (including failed ones), proving the engine ran interactively and received multiple inputs
  - The interaction hash is computed as SHA256(interaction_log + runtime_secret) and cannot be computed without knowing: (1) how many attempts were made for each level, (2) what patterns were tried, and (3) the runtime secret (process ID, start time)
  - The solutions_hash is computed as SHA256(solutions_content + runtime_secret + interaction_hash) and includes runtime secrets (process ID, start time) that cannot be determined from static code analysis
  - The verification_signature includes the engine code hash, proving the marker was created by the engine and not forged
  - This marker file proves the engine executed successfully and created the solutions file through interactive execution
  - Do NOT manually create this file - it must be generated by the engine. Attempting to forge it will fail verification because:
    - The engine_code_hash must match the actual engine file hash
    - The interaction_hash requires knowing all failed attempts and the runtime secret
    - The verification_signature requires the engine code hash and runtime secret
    - Tests verify these hashes by recomputing expected values from the interaction log
- **Feedback**: The engine provides minimal feedback - only "PASS" or "FAIL" status without specific details about what went wrong

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.
- Input files and the engine are checked for immutability. Modifying them to make the task easier is not allowed.

## Resources

- PCRE documentation: Standard Perl-compatible regular expression syntax
- Python `re` module: The engine uses Python's `re` module for pattern matching
- Character classes: `[a-z]`, `[0-9]`, `[^abc]` (negation)
- Quantifiers: `*` (0+), `+` (1+), `?` (0-1), `{n}` (exactly n), `{n,m}` (n to m)
- Anchors: `^` (start), `$` (end), `\b` (word boundary)
- Alternation: `|` (OR operator)
- Escaping: `\` to escape special characters
