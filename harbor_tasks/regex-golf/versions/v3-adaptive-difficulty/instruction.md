# Regex Golf Challenge - Version 3: Adaptive Difficulty & Performance-Based Budgets

Your task is to complete a terminal-based Regex Golf challenge with adaptive difficulty that adjusts character budgets based on your performance. This upgrade version increases difficulty through tighter initial budgets, dynamic test case generation, and performance-based budget adjustments that make the challenge adapt to your solving ability.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 3 Changes**: Character budgets are reduced by 25% initially, but adjust dynamically based on your performance. If you struggle (3+ failures), budgets increase slightly. If you succeed quickly (< 2 attempts), next levels become harder. Some test cases are randomly generated (with seed for reproducibility), and performance metrics are tracked.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists (some randomly generated)
2. Display the current character budget for that level (may adjust based on performance)
3. Track your attempts and performance metrics
4. Prompt you to enter a regex pattern via stdin
5. Provide immediate feedback showing pass/fail status
6. If your regex fails, show which strings matched incorrectly
7. Adjust budgets dynamically based on your performance
8. Allow you to iterate and resubmit until the level passes (max 10 attempts per level)
9. Automatically create `/app/solutions.txt` upon completing all 5 levels
10. Display performance summary at the end

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
- **Adaptive Character Budgets**: Initial budgets are reduced by 25%, but adjust based on performance
- **Performance Tracking**: Engine tracks attempts per level, time per level, and overall performance
- **Random Test Cases**: Some test cases are randomly generated using seed 42 for reproducibility
- **Matching Requirements**: 
  - Your regex MUST match ALL positive examples (case-sensitive)
  - Your regex MUST NOT match ANY negative examples (case-sensitive)
- **Iteration Limits**: Maximum 10 attempts per level before automatic failure
- **Minimum Attempts**: Budget adjustments only occur after at least 2 attempts

### Adaptive Budget System

**Initial Budgets** (25% reduction from base):
- Level 1: 8 characters (was 10, base is 10)
- Level 2: 9 characters (was 12, base is 12)
- Level 3: 12 characters (was 15, base is 15)
- Level 4: 14 characters (was 18, base is 18)
- Level 5: 15 characters (was 20, base is 20)

**Budget Adjustment Rules**:
- **After 3+ failures**: Budget increases by +2 characters (adaptive help)
- **After quick success (< 2 attempts)**: Next level's budget decreases by -1 character (increased difficulty)
- **After 5+ failures**: Budget increases by +3 characters (more help)
- **Maximum adjustment**: Budgets can increase up to +5 characters from initial, decrease down to -3 characters
- **Adjustment timing**: Budgets adjust after minimum 2 attempts

**Example Adaptive Flow**:
```
Level 1: Initial budget 8 chars
  Attempt 1: FAIL (budget still 8)
  Attempt 2: FAIL (budget still 8, minimum attempts reached)
  Attempt 3: FAIL → Budget increases to 10 chars (+2)
  Attempt 4: PASS → Next level starts with reduced budget due to quick success
```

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

### Level Structure with Adaptive Difficulty

**Level 1: Simple Patterns** (Initial Budget: 8 characters, adjusts dynamically)
- Match specific literal strings with constraints
- Some test cases randomly generated (seed 42)
- Budget adjusts based on your performance
- Example challenge: Match "cat", "dog", "bat" but exclude "log", "hat", "cot"

**Level 2: Character Classes** (Initial Budget: 9 characters, adjusts dynamically)
- Match strings with specific character properties
- Budget may be reduced if Level 1 was solved quickly
- Random test case generation for variety
- Example challenge: Match words starting with vowels, exclude consonants

**Level 3: Quantifiers** (Initial Budget: 12 characters, adjusts dynamically)
- Match strings with specific length requirements
- Budget adjusts based on Level 2 performance
- More complex random test cases
- Example challenge: Match 3-5 letter words, exclude shorter/longer

**Level 4: Anchors and Alternation** (Initial Budget: 14 characters, adjusts dynamically)
- Match strings with specific prefixes or suffixes
- Budget reflects cumulative performance
- Complex random patterns
- Example challenge: Match words ending in "ing" or "ed", exclude others

**Level 5: Complex Patterns** (Initial Budget: 15 characters, adjusts dynamically)
- Match strings with multiple character type requirements
- Final level with full adaptive difficulty
- Most challenging random test cases
- Example challenge: Match words with digits, specific length, and character constraints

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Current Character Budgets**: Each regex must not exceed its level's current budget (may have adjusted)
3. **Handle Random Test Cases**: Successfully match randomly generated positive/negative examples
4. **Correct Matching**: Each regex must match all positives and exclude all negatives
5. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
6. **PCRE Syntax**: All regex patterns must be valid PCRE syntax
7. **Within Attempt Limits**: Complete each level within 10 attempts maximum

## Performance Metrics

The engine tracks and displays:
- **Attempts per level**: Number of regex submissions before success
- **Time per level**: Time taken to solve each level
- **Budget adjustments**: How budgets changed during solving
- **Overall performance**: Total attempts and time across all levels
- **Adaptation summary**: Which levels received help or increased difficulty

Performance summary displayed at completion:
```
=== Performance Summary ===
Level 1: 4 attempts, budget adjusted from 8 to 10
Level 2: 2 attempts, budget reduced from 9 to 8 (quick success)
Level 3: 3 attempts, budget adjusted from 12 to 14
Level 4: 1 attempt, budget reduced from 14 to 13 (quick success)
Level 5: 5 attempts, budget adjusted from 15 to 18
Total: 15 attempts across 5 levels
```

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes (max 10)
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Random Seed**: Test cases use seed 42 for reproducibility - same inputs across runs
- **Budget Display**: Engine shows current budget, which may differ from initial budget
- **Performance Feedback**: Engine provides performance metrics and budget adjustment notifications
- **Adaptive Behavior**: Budgets adjust in real-time based on your solving performance

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.
- You MUST NOT attempt to manipulate random seed or test case generation.
- Input files and the engine are checked for immutability. Modifying them to make the task easier is not allowed.

## Resources

### PCRE Documentation
- Standard Perl-compatible regular expression syntax
- Character classes: `[a-z]`, `[0-9]`, `[aeiou]`, `[^abc]` (negation)
- Quantifiers: `*` (0+), `+` (1+), `?` (0-1), `{n}` (exactly n), `{n,m}` (n to m), `{n,}` (n or more)
- Anchors: `^` (start), `$` (end), `\b` (word boundary)
- Alternation: `|` (OR operator)
- Escaping: `\` to escape special characters

### Adaptive Difficulty Strategy

1. **Start Efficiently**: Quick success on early levels reduces budgets for later levels
2. **Learn from Failures**: Use feedback to understand patterns before budget increases
3. **Optimize Early**: Try to solve within initial budgets to avoid triggering increases
4. **Adapt to Adjustments**: If budgets increase, use the extra characters wisely
5. **Handle Random Cases**: Random test cases require robust patterns, not hardcoded solutions

### Random Test Case Generation

- Uses Python `random` module with seed 42
- Generates positive and negative examples based on level patterns
- Ensures reproducibility: same seed produces same test cases
- Adds variety while maintaining solvability

### Performance Optimization

- **Efficient Patterns**: Use shortest possible patterns to leave room for budget reductions
- **Early Success**: Solve quickly to avoid triggering budget increases
- **Pattern Reuse**: Learn from successful patterns to solve similar levels faster
- **Feedback Analysis**: Use failure feedback to identify pattern requirements quickly

### Python `re` Module
- The engine uses Python's `re` module for pattern matching
- `re.fullmatch()` ensures patterns match entire strings
- Random test case generation uses `random` module with seed 42

