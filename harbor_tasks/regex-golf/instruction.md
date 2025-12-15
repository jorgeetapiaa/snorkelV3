# Regex Golf Challenge - Version 2: Multiple Constraints Per Level

Your task is to complete a terminal-based Regex Golf challenge where each level has multiple simultaneous requirements beyond simple matching. This upgrade version increases difficulty by requiring specific regex features, forbidding certain patterns, and enforcing meta-constraints that combine multiple rules.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 2 Changes**: Each level specifies required regex features (e.g., "must use character class", "must use quantifier range"), forbids certain features (e.g., "no alternation allowed"), and includes meta-constraints that combine multiple rules (e.g., "regex must be shorter than X chars AND use feature Y").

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
  1:^[cd][ao][tg]$
  2:^[a-z]{3,5}$
  3:^[^aeiou][a-z]+$
  4:^[a-z]+\bing\b$
  5:^[a-z]*[0-9]+[a-z]*$
  ```

### Level Structure with Multiple Constraints

**Level 1: Required Feature - Character Class, Forbidden - Alternation** (Budget: 30 characters)
- **Required**: Must use character class `[...]`
- **Forbidden**: Cannot use alternation `|`
- Match specific literal strings with constraints
- Must solve using only character classes, quantifiers, and anchors
- Constraint validation: Engine checks for `[` and `]` presence, absence of `|`

**Level 2: Required Features - Quantifier Range AND Anchor** (Budget: 40 characters)
- **Required**: Must use quantifier with range `{n,m}` AND anchor `^` or `$`
- **Forbidden**: Cannot use word boundary `\b`
- Match strings with specific length requirements
- Must combine quantifier ranges with start/end anchors
- Constraint validation: Engine checks for `{` with numbers and `^` or `$`

**Level 3: Required Feature - Negative Character Class** (Budget: 50 characters)
- **Required**: Must use negative character class `[^...]`
- **Forbidden**: Cannot use simple alternation for exclusions
- Match strings excluding specific character sets
- Must use negation within character classes
- Constraint validation: Engine checks for `[^` pattern

**Level 4: Required Features - Word Boundary AND Alternation** (Budget: 40 characters)
- **Required**: Must use word boundary `\b` AND alternation `|`
- **Forbidden**: None specified
- Match words with specific suffixes using word boundaries
- Must combine word boundaries with alternation
- Constraint validation: Engine checks for `\b` and `|` presence

**Level 5: Meta-Constraint - Multiple Features AND Budget** (Budget: 20 characters)
- **Required**: None specified
- **Forbidden**: None specified
- **Meta-Constraint**: Regex must be under 18 characters AND use alternation AND use at least 3 features
- Match strings with multiple character type requirements
- Must satisfy both feature requirements and budget constraint
- Constraint validation: Engine validates feature count, alternation presence, and character count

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
