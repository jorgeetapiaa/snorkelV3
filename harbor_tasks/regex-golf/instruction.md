# Regex Golf Challenge - Version 3: Advanced PCRE Features

Your task is to complete a terminal-based Regex Golf challenge where each level has multiple simultaneous requirements beyond simple matching. This version requires advanced regex features including lookahead/lookbehind assertions, backreferences, and named groups. The engine uses Python's `re` module, which supports most PCRE-compatible features but does not support atomic groups or possessive quantifiers.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will present each level with positive and negative examples, display constraints, and prompt you to enter regex patterns. Upon completing all 5 levels, it will automatically create `/app/solutions.txt`.

## Rules and Constraints

### Regex Requirements
- **Python re Module**: Your regex must be valid Python `re` module syntax (PCRE-compatible for most features)
- **Character Budget**: Each level has a maximum character count
- **Required Features**: Each level specifies regex features that MUST be present in your solution
- **Forbidden Features**: Each level may specify regex features that MUST NOT be present in your solution
- **Meta-Constraints**: Some levels combine multiple constraints (e.g., "use feature X AND be under Y characters")
- **Matching Requirements**: 
  - Your regex MUST match ALL positive examples (case-sensitive)
  - Your regex MUST NOT match ANY negative examples (case-sensitive)
- **Iteration**: You can submit multiple regex patterns per level until you find one that passes

### Output Format

Upon successful completion of all 5 levels, the engine will automatically create `/app/solutions.txt` with the following format:
- One line per level
- Format: `LEVEL_NUMBER:REGEX_PATTERN`

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Character Budgets**: Each regex must not exceed its level's character budget
3. **Meet Required Features**: Each regex must include all required features specified for that level
4. **Avoid Forbidden Features**: Each regex must NOT include any forbidden features specified for that level
5. **Satisfy Meta-Constraints**: Levels with meta-constraints must satisfy all combined requirements
6. **Correct Matching**: Each regex must match all positives and exclude all negatives
7. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
8. **Python re Syntax**: All regex patterns must be valid Python `re` module syntax (PCRE-compatible for supported features)
9. **Advanced Feature Validation**: Backreferences must reference valid groups, lookbehind patterns must have fixed width

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Constraint Priority**: Constraint validation happens before matching tests - if constraints fail, matching is not tested
- **Engine Execution Marker**: Upon successful completion, the engine creates `/app/.engine_completed` marker file with cryptographic verification data. Do NOT manually create this file.

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.

## Advanced Regex Features

The task may require use of (all supported by Python's `re` module):
- **Lookahead Assertions**: `(?=pattern)` (positive), `(?!pattern)` (negative)
- **Lookbehind Assertions**: `(?<=pattern)` (positive), `(?<!pattern)` (negative) - must have fixed width
- **Backreferences**: `\1`, `\2`, etc., or `\g<name>`, `\k<name>` - must reference valid groups
- **Named Groups**: `(?P<name>pattern)`

**Note**: The engine uses Python's `re` module, which does NOT support atomic groups `(?>pattern)` or possessive quantifiers (`*+`, `++`, `?+`, `{n}+`, `{n,m}+`). These features will cause compilation errors if used.
