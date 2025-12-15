# Regex Golf Challenge - Version 3: Advanced PCRE Features

Your task is to complete a terminal-based Regex Golf challenge where each level has multiple simultaneous requirements beyond simple matching. This upgrade version increases difficulty by requiring advanced PCRE features including lookahead/lookbehind assertions, backreferences, named groups, and atomic groups.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 3 Changes**: Adds support for advanced PCRE features including lookahead/lookbehind assertions, backreferences, named groups, and atomic groups. Levels may require these advanced features, and some levels may forbid basic features while requiring advanced ones. This version builds upon Version 2's constraint system with additional complexity.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists
2. Display the character budget and all constraints for that level
3. Show required features and forbidden features
4. Prompt you to enter a regex pattern via stdin
5. Validate that your regex meets all constraints (features, forbidden patterns, etc.)
6. Provide immediate feedback showing pass/fail status and which constraints failed
7. If your regex fails, show which strings matched incorrectly AND which constraints were violated
8. Allow you to iterate and resubmit until the level passes
9. Automatically create `/app/solutions.txt` upon completing all 5 levels

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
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
- Example:
  ```
  1:^.*
  2:^.*
  3:^.*
  4:^.*
  5:^.*
  ```

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Character Budgets**: Each regex must not exceed its level's character budget
3. **Meet Required Features**: Each regex must include all required features specified for that level
4. **Avoid Forbidden Features**: Each regex must NOT include any forbidden features specified for that level
5. **Satisfy Meta-Constraints**: Levels with meta-constraints must satisfy all combined requirements
6. **Correct Matching**: Each regex must match all positives and exclude all negatives
7. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
8. **PCRE Syntax**: All regex patterns must be valid PCRE syntax
9. **Constraint Validation**: The engine validates all constraints before testing matching
10. **Advanced Feature Validation**: Backreferences must reference valid groups, lookbehind patterns must have fixed width
11. **Advanced Features**: Solutions must use required advanced features (lookahead, lookbehind, backreference, named_group, atomic_group) when specified

## Additional Constraints Details

### Constraint Types

1. **Required Features**: Regex must contain specific syntax elements
   - Examples: "must use character class", "must use quantifier range", "must use word boundary"
   - Validation: Engine parses regex to detect feature presence

2. **Forbidden Features**: Regex must NOT contain specific syntax elements
   - Examples: "no alternation", "no word boundaries", "no anchors"
   - Validation: Engine parses regex to detect feature absence

3. **Meta-Constraints**: Combined requirements that must all be satisfied
   - Examples: "under X characters AND use feature Y", "use feature A OR feature B"
   - Validation: Engine checks all parts of the meta-constraint

### Constraint Feedback

When a regex fails constraint validation, the engine provides specific feedback:
- "Constraint violation: Required feature 'character class' not found"
- "Constraint violation: Forbidden feature 'alternation' detected"
- "Constraint violation: Meta-constraint 'under 18 chars AND alternation' failed: regex is 19 characters"

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Detailed Feedback**: The engine provides feedback on both matching failures AND constraint violations
- **Constraint Priority**: Constraint validation happens before matching tests - if constraints fail, matching is not tested
- **Engine Execution Marker**: Upon successful completion, the engine creates `/app/.engine_completed` marker file containing:
  - A timestamp line starting with `completed_at_`
  - An `engine_code_hash:` line containing the SHA256 hash of the engine file itself, proving the marker was created by the correct engine
  - A cryptographic hash line `solutions_hash:` followed by the SHA256 hash of the solutions.txt content combined with runtime secrets and interaction hash
  - An `interaction_hash:` line containing the SHA256 hash of all regex inputs received during the interactive session combined with runtime secrets
  - An `interaction_log:` section containing all regex attempts in the format `level:attempt_number:regex` per line (e.g., `1:1:^cat$`, `1:2:^dog$`, `1:3:^(cat|dog)$`), where attempt_number indicates which attempt this was for that level
  - A `verification_signature:` line containing HMAC-SHA256(engine_code_hash + solutions_content + interaction_log + runtime_secret, hmac_secret), proving the marker was created by the engine. The HMAC secret is derived from the engine code hash, making it verifiable by tests while proving engine execution.
  - The interaction log includes ALL attempts (including failed ones), proving the engine ran interactively and received multiple inputs
  - The interaction hash is computed as SHA256(interaction_log + runtime_secret) and cannot be computed without knowing: (1) how many attempts were made for each level, (2) what patterns were tried, and (3) the runtime secret (process ID, start time)
  - The solutions_hash is computed as SHA256(solutions_content + runtime_secret + interaction_hash) and includes runtime secrets (process ID, start time) that cannot be determined from static code analysis
  - The verification_signature includes the engine code hash, proving the marker was created by the engine and not forged
  - This marker file proves the engine executed successfully and created the solutions file through interactive execution
  - Do NOT manually create this file - it must be generated by the engine. Attempting to forge it will fail verification because:
    - The engine_code_hash must match the actual engine file hash
    - The interaction_hash requires knowing all failed attempts and the runtime secret
    - The verification_signature requires the engine code hash, runtime secret, and HMAC secret (derived from engine code hash)
    - Tests verify these hashes by checking consistency and recomputing expected values from the interaction log where possible

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.
- Input files and the engine are checked for immutability. Modifying them to make the task easier is not allowed.

## Resources

### PCRE Documentation
- Standard Perl-compatible regular expression syntax
- Character classes: `[a-z]`, `[0-9]`, `[aeiou]`, `[^abc]` (negation)
- Quantifiers: `*` (0+), `+` (1+), `?` (0-1), `{n}` (exactly n), `{n,m}` (n to m), `{n,}` (n or more)
- Anchors: `^` (start), `$` (end), `\b` (word boundary)
- Alternation: `|` (OR operator)
- Escaping: `\` to escape special characters

### Constraint-Specific Resources

**Character Classes**:
- Positive: `[a-z]` matches lowercase letters
- Negative: `[^a-z]` matches anything except lowercase letters
- Ranges: `[0-9]`, `[A-Z]`, `[a-zA-Z0-9]`

**Quantifiers with Ranges**:
- `{3}` exactly 3 times
- `{3,5}` between 3 and 5 times
- `{3,}` 3 or more times

**Word Boundaries**:
- `\b` matches word boundary (between word and non-word characters)
- Useful for matching whole words: `\bcat\b` matches "cat" but not "category"

**Alternation**:
- `(a|b|c)` matches a, b, or c
- Can be combined with other features: `^(cat|dog)$`

### Strategy for Multiple Constraints

1. **Read All Constraints First**: Understand required and forbidden features before writing regex
2. **Plan Feature Usage**: Decide which features to use to satisfy requirements
3. **Check Forbidden Features**: Ensure your solution doesn't use forbidden syntax
4. **Optimize for Budget**: If meta-constraints include budget limits, optimize accordingly
5. **Test Incrementally**: Start with required features, then add matching logic

### Python `re` Module
- The engine uses Python's `re` module for pattern matching
- `re.fullmatch()` ensures patterns match entire strings
- Constraint validation uses regex parsing to detect feature usage

## Advanced PCRE Features (Version 3)

### Lookahead Assertions
- **Positive Lookahead** `(?=pattern)`: Asserts that pattern exists ahead without consuming characters
  - Example: `^(?=.*[A-Z])(?=.*[0-9]).+$` matches strings containing both uppercase letter AND digit
  - Useful for requiring multiple conditions without consuming input
- **Negative Lookahead** `(?!pattern)`: Asserts that pattern does NOT exist ahead
  - Example: `^(?!.*abc).+$` matches strings that do NOT contain "abc"
  - Useful for excluding patterns

### Lookbehind Assertions
- **Positive Lookbehind** `(?<=pattern)`: Asserts that pattern exists behind (fixed-width only)
  - Example: `(?<=prefix)match` matches "match" only after "prefix"
  - **Important**: Lookbehind patterns must have fixed width (no variable-length quantifiers like `*`, `+`, `{n,m}`)
- **Negative Lookbehind** `(?<!pattern)`: Asserts that pattern does NOT exist behind (fixed-width only)
  - Example: `(?<!prefix)match` matches "match" only when NOT after "prefix"
  - **Important**: Must have fixed width

### Backreferences
- **Numeric Backreferences**: `\1`, `\2`, etc. refer to capturing groups by order
  - Example: `(\w+)\s+\1` matches repeated words like "cat cat" or "dog dog"
  - Backreferences must reference a valid capturing group defined earlier in the pattern
- **Named Backreferences**: `\g<name>` or `\k<name>` refer to named groups
  - Example: `(?P<word>\w+)\s+\g<word>` matches repeated words using named groups
  - Must reference a valid named group

### Named Groups
- **Syntax**: `(?P<name>pattern)` creates a named capturing group
  - Example: `(?P<year>\d{4})-(?P<month>\d{2})` captures year and month with names
  - Names must be valid identifiers (alphanumeric and underscore)
  - Groups can be referenced by name in backreferences: `\g<name>` or `\k<name>`

### Atomic Groups and Possessive Quantifiers
- **Atomic Groups**: `(?>pattern)` prevents backtracking
  - Example: `(?>a+)b` prevents backtracking on the `a+` part
  - Useful for performance optimization and preventing catastrophic backtracking
- **Possessive Quantifiers**: `*+`, `++`, `?+`, `{n}+`, `{n,m}+` are possessive
  - Example: `a++b` is possessive (equivalent to `(?>a+)b`)
  - Prevents backtracking, improving performance
  - Can change matching behavior compared to greedy quantifiers

### Advanced Feature Validation

**Backreference Validation**:
- All backreferences must reference valid capturing groups
- Invalid backreferences will cause constraint validation to fail
- Example: `\1` requires at least one capturing group before it

**Lookbehind Width Validation**:
- Lookbehind patterns must have fixed width
- Variable-width patterns (using `*`, `+`, `{n,m}`) are not allowed
- The engine validates this at constraint check time

### Advanced Feature Examples

**Lookahead Example**:
- Pattern: `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9]).+$`
- Matches: Strings containing uppercase, lowercase, AND digit
- Use case: Password validation requiring multiple character types

**Lookbehind Example**:
- Pattern: `(?<=prefix)match`
- Matches: "match" only when preceded by "prefix"
- Use case: Position-based matching

**Backreference Example**:
- Pattern: `(\w+)\s+\1`
- Matches: Repeated words like "cat cat", "dog dog"
- Use case: Finding duplicate words

**Named Group Example**:
- Pattern: `(?P<word>\w+)\s+(?P=word)`
- Matches: Repeated words using named groups
- Use case: More readable backreferences

**Atomic Group Example**:
- Pattern: `(?>a+)b`
- Matches: One or more 'a' followed by 'b', but prevents backtracking
- Use case: Performance optimization

**Possessive Quantifier Example**:
- Pattern: `a++b`
- Matches: One or more 'a' followed by 'b' (possessive)
- Use case: Preventing backtracking for performance
