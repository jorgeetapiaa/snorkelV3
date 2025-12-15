# Regex Golf Challenge - Version 1: Tighter Budgets & Complex Patterns

Your task is to complete a terminal-based Regex Golf challenge with significantly tighter character budgets and more sophisticated pattern requirements. This upgrade version increases difficulty by reducing character budgets by 20-30% and requiring more complex regex patterns that combine multiple features simultaneously.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 1 Changes**: Character budgets are reduced by 20-30% compared to the base version, and each level requires combining multiple regex features (character classes, quantifiers, anchors, alternation) simultaneously.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists
2. Display the reduced character budget for that level
3. Prompt you to enter a regex pattern via stdin
4. Provide immediate feedback showing pass/fail status
5. If your regex fails, show which strings matched incorrectly
6. Allow you to iterate and resubmit until the level passes
7. Automatically create `/app/solutions.txt` upon completing all 5 levels

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
- **Tighter Character Budgets**: Each level has a reduced maximum character count (20-30% reduction from base)
- **Feature Requirements**: Each regex must use at least 2 different regex features (character classes, quantifiers, anchors, alternation, word boundaries, negative classes)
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
  2:^[aeiou][a-z]{2,}$
  3:^[a-z]{3,5}$
  4:^[a-z]+\b(ing|ed)$
  5:^[a-z]*[0-9][a-z0-9]*$
  ```

### Level Structure with Tighter Budgets

**Level 1: Simple Patterns with Reduced Budget** (Budget: 8 characters, was 10)
- Match specific literal strings with constraints
- Must use character classes OR alternation
- Basic pattern optimization required
- Example challenge: Match "cat", "dog", "bat" but exclude "log", "hat", "cot"
- Must combine at least 2 regex features

**Level 2: Character Classes with Constraints** (Budget: 10 characters, was 12)
- Match strings with specific character properties
- Must use character classes like `[a-z]`, `[0-9]`, `[aeiou]`
- Must also use quantifiers or anchors
- May require negative character classes `[^...]`
- Example challenge: Match words starting with vowels, exclude consonants, with length constraints

**Level 3: Quantifiers with Ranges** (Budget: 12 characters, was 15)
- Match strings with specific length requirements
- Must use quantifiers with ranges like `{n,m}`, `{n,}`, `{n}`
- Must combine with character classes and anchors
- Example challenge: Match 3-5 letter words starting with consonants, exclude others

**Level 4: Anchors and Alternation Combined** (Budget: 15 characters, was 18)
- Match strings with specific prefixes or suffixes
- Must use anchors `^` and `$` to match start/end of string
- Must use alternation `|` to match multiple patterns
- May require word boundaries `\b`
- Example challenge: Match words ending in "ing" or "ed" with specific prefixes

**Level 5: Multiple Features Required** (Budget: 16 characters, was 20)
- Match strings with multiple character type requirements
- Must combine character classes, quantifiers, anchors, and alternation
- May require negative character classes `[^...]`
- Must use at least 3 different regex features
- Example challenge: Match words with digits, specific length, and character constraints

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Reduced Character Budgets**: Each regex must not exceed its level's reduced character budget
3. **Use Multiple Features**: Each regex must use at least 2 different regex features (Level 5 requires 3+)
4. **Correct Matching**: Each regex must match all positives and exclude all negatives
5. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
6. **PCRE Syntax**: All regex patterns must be valid PCRE syntax
7. **Feature Validation**: The engine validates that required features are present in your regex

## Additional Constraints

### Feature Requirements Per Level
- **Level 1**: Must use character classes OR alternation (minimum 2 features)
- **Level 2**: Must use character classes AND (quantifiers OR anchors) (minimum 2 features)
- **Level 3**: Must use quantifiers with ranges AND character classes AND anchors (minimum 3 features)
- **Level 4**: Must use anchors AND alternation AND (quantifiers OR word boundaries) (minimum 3 features)
- **Level 5**: Must use at least 3 different features from: character classes, quantifiers, anchors, alternation, word boundaries, negative classes

### Budget Comparison
- Base version budgets: 10, 12, 15, 18, 20 characters
- Version 1 budgets: 8, 10, 12, 15, 16 characters (20-30% reduction)

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Feedback**: The engine provides detailed feedback showing which strings matched incorrectly on failures
- **Feature Detection**: The engine automatically detects which regex features you're using and validates requirements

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

### Optimization Strategies
- Use character classes instead of alternation when possible (shorter)
- Combine constraints efficiently (e.g., `[a-z]{3,5}` instead of `[a-z][a-z][a-z]|[a-z]{4}|[a-z]{5}`)
- Use anchors strategically to avoid unnecessary matching
- Leverage negative character classes `[^...]` to exclude patterns efficiently
- Consider word boundaries `\b` for word-level matching

### Python `re` Module
- The engine uses Python's `re` module for pattern matching
- `re.fullmatch()` ensures patterns match entire strings
- Feature detection uses regex parsing to identify used features

