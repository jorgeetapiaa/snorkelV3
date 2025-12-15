# Regex Golf Challenge - Version 5: Advanced PCRE Features & Expert Patterns

Your task is to complete a terminal-based Regex Golf challenge requiring advanced PCRE (Perl Compatible Regular Expression) features including lookaheads, lookbehinds, backreferences, non-capturing groups, and possessive quantifiers. This upgrade version represents the highest difficulty level, requiring expert-level regex knowledge and optimal pattern construction.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 5 Changes**: Each level requires specific advanced PCRE features (lookaheads, lookbehinds, backreferences, non-capturing groups, possessive quantifiers). Patterns must solve complex matching problems like balanced parentheses, palindromes, email validation, and other expert-level challenges. Character budgets are very tight, requiring optimal pattern construction.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists
2. Display the character budget and required advanced PCRE features for that level
3. Show which advanced features must be used
4. Prompt you to enter a regex pattern via stdin
5. Validate that your regex uses required advanced features
6. Provide immediate feedback showing pass/fail status
7. If your regex fails, show which strings matched incorrectly AND which required features are missing
8. Allow you to iterate and resubmit until the level passes
9. Automatically create `/app/solutions.txt` upon completing all 5 levels

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
- **Advanced Features Required**: Each level requires specific advanced PCRE features
- **Tight Character Budgets**: Very strict character limits requiring optimal patterns
- **Complex Patterns**: Must solve expert-level matching problems
- **Matching Requirements**: 
  - Your regex MUST match ALL positive examples (case-sensitive)
  - Your regex MUST NOT match ANY negative examples (case-sensitive)
- **Iteration**: You can submit multiple regex patterns per level until you find one that passes

### Advanced PCRE Features

**Lookaheads**:
- Positive lookahead: `(?=...)` - asserts that pattern follows current position
- Negative lookahead: `(?!...)` - asserts that pattern does NOT follow current position
- Example: `^(?=.*[A-Z])(?=.*[0-9]).+$` matches strings with both uppercase and digit

**Lookbehinds**:
- Positive lookbehind: `(?<=...)` - asserts that pattern precedes current position
- Negative lookbehind: `(?<!...)` - asserts that pattern does NOT precede current position
- Example: `(?<=@)[a-z]+` matches domain after @ symbol

**Backreferences**:
- Numeric: `\1`, `\2`, `\3`, etc. - references captured groups
- Named: `\k<name>` - references named captured groups
- Example: `(.)\1` matches doubled characters (e.g., "aa", "bb")

**Non-Capturing Groups**:
- `(?:...)` - groups without capturing
- Useful for alternation without creating backreferences
- Example: `(?:cat|dog)` groups without capturing

**Possessive Quantifiers**:
- `++`, `*+`, `?+`, `{n}+`, `{n,m}+` - possessive (greedy, no backtracking)
- More efficient than greedy quantifiers
- Example: `.*+` matches as much as possible without backtracking

### Output Format

Upon successful completion of all 5 levels, the engine will automatically create `/app/solutions.txt` with the following format:
- One line per level
- Format: `LEVEL_NUMBER:REGEX_PATTERN`
- Example:
  ```
  1:(.)\1
  2:(?=.*[A-Z])(?=.*[0-9]).+
  3:(?<=@)[a-z]+\.[a-z]{2,3}
  4:(?:\([^)]*\))*
  5:^(?=.*[A-Z])(?=.*[0-9])(?=.*[@#$]).+$
  ```

### Level Structure with Advanced Features

**Level 1: Backreferences - Doubled Characters** (Budget: 8 characters)
- **Required Feature**: Must use backreferences `\1`, `\2`, etc.
- Match words with doubled letters (consecutive repeated characters)
- Exclude words without doubled letters
- Example challenge: Match "hello", "coffee", "letter" but exclude "world", "test", "single"
- **Solution concept**: Use capturing group and backreference: `(.)\1` or `([a-z])\1`
- **Validation**: Engine checks for backreference syntax `\1` through `\9`

**Level 2: Lookaheads - Multiple Conditions** (Budget: 20 characters)
- **Required Feature**: Must use positive lookahead `(?=...)` or negative lookahead `(?!...)`
- Match strings satisfying multiple conditions simultaneously
- Exclude strings missing any condition
- Example challenge: Match passwords with uppercase AND digit (both required)
- **Solution concept**: Use multiple lookaheads: `^(?=.*[A-Z])(?=.*[0-9]).+$`
- **Validation**: Engine checks for lookahead syntax `(?=...)` or `(?!...)`

**Level 3: Lookbehinds - Context-Dependent Matching** (Budget: 25 characters)
- **Required Feature**: Must use positive lookbehind `(?<=...)` or negative lookbehind `(?<!...)`
- Match strings based on preceding context
- Exclude strings without proper context
- Example challenge: Match email domains (text after @ symbol)
- **Solution concept**: Use lookbehind: `(?<=@)[a-z]+\.[a-z]{2,3}`
- **Validation**: Engine checks for lookbehind syntax `(?<=...)` or `(?<!...)`

**Level 4: Non-Capturing Groups - Efficient Alternation** (Budget: 18 characters)
- **Required Feature**: Must use non-capturing groups `(?:...)`
- Match strings with alternation without creating backreferences
- Exclude strings not matching alternation
- Example challenge: Match balanced parentheses patterns
- **Solution concept**: Use non-capturing groups: `(?:\([^)]*\))*` or `(?:cat|dog)+`
- **Validation**: Engine checks for non-capturing group syntax `(?:...)`

**Level 5: Combined Advanced Features** (Budget: 35 characters)
- **Required Features**: Must use at least 2 advanced features from: lookaheads, lookbehinds, backreferences, non-capturing groups
- Match strings requiring multiple advanced features simultaneously
- Exclude strings not satisfying all requirements
- Example challenge: Match complex passwords with uppercase, digit, special character, and no consecutive repeated characters
- **Solution concept**: Combine features: `^(?=.*[A-Z])(?=.*[0-9])(?=.*[@#$])(?!.*(.)\1).+$`
- **Validation**: Engine checks for multiple advanced features

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Character Budgets**: Each regex must not exceed its level's character budget
3. **Use Required Advanced Features**: Each regex must use the required advanced PCRE features
4. **Solve Complex Patterns**: Patterns must correctly solve expert-level matching problems
5. **Correct Matching**: Each regex must match all positives and exclude all negatives
6. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
7. **PCRE Syntax**: All regex patterns must be valid PCRE syntax
8. **Feature Validation**: Engine validates that required advanced features are present

## Advanced Feature Requirements Per Level

### Level 1: Backreferences
- **Required**: Must use numeric backreferences `\1` through `\9`
- **Pattern Type**: Doubled characters, repeated patterns
- **Example Solutions**: `(.)\1`, `([a-z])\1`, `(.)\1.*\1`

### Level 2: Lookaheads
- **Required**: Must use positive `(?=...)` or negative `(?!...)` lookahead
- **Pattern Type**: Multiple simultaneous conditions
- **Example Solutions**: `^(?=.*[A-Z])(?=.*[0-9]).+$`, `(?!.*bad).*good`

### Level 3: Lookbehinds
- **Required**: Must use positive `(?<=...)` or negative `(?<!...)` lookbehind
- **Pattern Type**: Context-dependent matching
- **Example Solutions**: `(?<=@)[a-z]+`, `(?<!^)word`

### Level 4: Non-Capturing Groups
- **Required**: Must use non-capturing groups `(?:...)`
- **Pattern Type**: Efficient alternation, grouping without capturing
- **Example Solutions**: `(?:cat|dog)+`, `(?:\([^)]*\))*`

### Level 5: Combined Features
- **Required**: Must use at least 2 advanced features
- **Pattern Type**: Complex patterns requiring multiple advanced features
- **Example Solutions**: `^(?=.*[A-Z])(?=.*[0-9])(?!.*(.)\1).+$` (lookaheads + backreference)

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Feature Detection**: Engine validates advanced feature usage through regex parsing
- **Complex Patterns**: These levels require deep understanding of regex engine behavior
- **Optimization Critical**: Tight budgets require optimal use of advanced features

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.
- You MUST NOT attempt to bypass feature validation.
- Input files and the engine are checked for immutability. Modifying them to make the task easier is not allowed.

## Resources

### Advanced PCRE Documentation

**Lookaheads**:
- Positive: `(?=pattern)` - asserts pattern follows
- Negative: `(?!pattern)` - asserts pattern does NOT follow
- Examples:
  - `^(?=.*[A-Z])` - string contains uppercase
  - `(?!.*bad)` - string does not contain "bad"
  - `^(?=.*[A-Z])(?=.*[0-9])` - string has both uppercase and digit

**Lookbehinds**:
- Positive: `(?<=pattern)` - asserts pattern precedes
- Negative: `(?<!pattern)` - asserts pattern does NOT precede
- Examples:
  - `(?<=@)[a-z]+` - lowercase after @
  - `(?<!^)word` - "word" not at start
  - Fixed-width lookbehinds only in some engines

**Backreferences**:
- Numeric: `\1`, `\2`, `\3`, etc. - reference captured groups by number
- Named: `\k<name>` - reference named captured groups
- Examples:
  - `(.)\1` - doubled character
  - `([a-z])\1+` - repeated lowercase letter
  - `(.)(.)\2\1` - palindrome pattern

**Non-Capturing Groups**:
- `(?:pattern)` - group without capturing
- Useful for alternation: `(?:cat|dog)` groups without `\1` reference
- More efficient than capturing groups when backreferences aren't needed

**Possessive Quantifiers**:
- `++`, `*+`, `?+`, `{n}+`, `{n,m}+` - possessive (no backtracking)
- More efficient: `.*+` matches as much as possible without giving back
- Use when backtracking isn't needed

### Complex Pattern Examples

**Balanced Parentheses** (simplified):
- Pattern: `(?:\([^)]*\))*` - matches pairs of parentheses
- Uses non-capturing groups for efficiency

**Password Validation** (multiple conditions):
- Pattern: `^(?=.*[A-Z])(?=.*[0-9])(?=.*[@#$]).+$`
- Uses multiple positive lookaheads for simultaneous conditions

**Email Domain Extraction**:
- Pattern: `(?<=@)[a-z]+\.[a-z]{2,3}`
- Uses lookbehind to match after @ symbol

**No Consecutive Repeats**:
- Pattern: `(?!.*(.)\1)` - negative lookahead with backreference
- Ensures no character repeats consecutively

### Strategy for Advanced Features

1. **Understand Feature Purpose**: Know when each advanced feature is needed
2. **Combine Efficiently**: Use multiple features together when required
3. **Optimize Patterns**: Advanced features can make patterns shorter
4. **Test Incrementally**: Build complex patterns step by step
5. **Use Lookaheads for Multiple Conditions**: More efficient than alternation
6. **Use Backreferences for Repetition**: Detect repeated patterns efficiently
7. **Use Non-Capturing Groups**: When alternation is needed without capturing

### Python `re` Module
- The engine uses Python's `re` module for pattern matching
- `re.fullmatch()` ensures patterns match entire strings
- Advanced feature validation uses regex parsing to detect feature usage
- Note: Python's `re` module supports lookaheads, lookbehinds, backreferences, and non-capturing groups
- Python's `re` module does NOT support possessive quantifiers (use `++` syntax may not work, use `*` with careful design instead)

