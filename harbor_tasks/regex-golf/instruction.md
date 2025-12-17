# Regex Golf Challenge - Version 4: Expert-Level PCRE Challenge

Your task is to complete a terminal-based Regex Golf challenge where each level has multiple simultaneous requirements beyond simple matching. This EXPERT-LEVEL version requires advanced regex features including lookahead/lookbehind assertions, backreferences, and named groups, combined with complex semantic pattern matching under extremely tight character budgets. The engine uses Python's `re` module, which supports most PCRE-compatible features but does not support atomic groups or possessive quantifiers.

**⚠️ WARNING: This is an EXPERT level challenge with very tight character budgets (12-20 characters) and complex semantic requirements!**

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
- **Engine Execution Marker**: Upon successful completion, the engine creates `/app/.engine_completed` marker file with cryptographic verification data. See "Engine Execution Tracking and Verification" section below for details. Do NOT manually create this file.

## Engine Execution Tracking and Verification

The engine tracks all interactions and creates cryptographic verification data to ensure solutions are generated through legitimate engine execution, not by manually creating files.

### Interaction Log

The engine automatically logs **every regex pattern you submit** during the interactive session, including both successful and failed attempts. This log is required for verification and proves that you actually ran the engine interactively.

**Interaction Log Format:**
- Each entry follows the format: `level:attempt:regex`
  - `level`: The level number (1-5)
  - `attempt`: The attempt number for that level (sequential, starting from 1)
  - `regex`: The regex pattern you submitted
- Example entries:
  ```
  1:1:abc
  1:2:^abc$
  2:1:def
  ```

**Interaction Log Requirements:**
- The log must contain entries for all 5 levels
- Attempt numbers must be sequential starting from 1 for each level
- Your final solution for each level must appear in the log
- The log must be non-empty (you must submit at least one regex per level)

### Marker File Structure

The `/app/.engine_completed` marker file has a specific structure that is automatically created by the engine:

```
completed_at_<timestamp>
engine_code_hash:<64-hex-character-hash>
solutions_hash:<64-hex-character-hash>
interaction_hash:<64-hex-character-hash>
interaction_log:
<interaction log entries, one per line>
verification_signature:<64-hex-character-hash>
```

**Marker File Components:**
- `completed_at_<timestamp>`: Unix timestamp when the engine completed
- `engine_code_hash`: SHA256 hash of the engine file (verifies engine wasn't modified)
- `solutions_hash`: SHA256 hash of solutions content combined with runtime secret and interaction hash
- `interaction_hash`: SHA256 hash of interaction log combined with runtime secret
- `interaction_log:`: Header line followed by all interaction log entries
- `verification_signature`: HMAC-SHA256 signature for cryptographic verification

### Cryptographic Verification

The engine uses cryptographic hashing and HMAC signatures to create an unbreakable verification chain that proves:
1. The engine was actually executed (not bypassed)
2. The engine file was not modified
3. Solutions were generated through interactive execution
4. The marker file was created by the engine (not manually fabricated)

**Cryptographic Chain:**
- All hashes use a `runtime_secret` that includes process ID and start time (cannot be predicted)
- `interaction_hash = SHA256(interaction_log + runtime_secret)`
- `solutions_hash = SHA256(solutions_content + runtime_secret + interaction_hash)`
- `verification_signature = HMAC-SHA256(engine_code_hash + solutions_content + interaction_log + runtime_secret, hmac_secret)`

This cryptographic chain ensures that:
- You cannot fake the marker file without knowing the runtime secret (which requires actually running the engine)
- All components are cryptographically linked - changing one invalidates the others
- The interaction log, solutions, and engine integrity are all verified together

**Verification Limitations:**
The tests verify the cryptographic structure and linking of hashes, but cannot recompute the exact expected values because the `runtime_secret` includes process ID and start time that are only known at engine execution time. The tests verify:
- Hash format (64 hex characters)
- Cryptographic linking (changing one component changes dependent hashes)
- Inclusion of runtime secret (hashes differ from simple constructions without the secret)
- Engine code hash matches the expected baseline (strong anti-tampering check)

However, the exact values of `interaction_hash`, `solutions_hash`, and `verification_signature` cannot be precomputed or verified against expected values because they depend on the runtime secret. The tests verify their structure and cryptographic properties rather than exact values.

**Important:** Do NOT attempt to manually create or modify the marker file. While the tests verify cryptographic structure rather than exact values, any attempt to fabricate the marker file must satisfy complex cryptographic linking requirements that are extremely difficult to satisfy without actually running the engine.

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.

## Level Specifications (EXACT REQUIREMENTS)

### Level 1: Doubled Letter Patterns - 12 character budget
- **MUST match**: Words with consecutive doubled letters (e.g., "hello", "coffee", "letter", "middle")
- **MUST NOT match**: Words without doubled letters (e.g., "world", "test", "code") OR words starting with doubled letters (e.g., "llama", "aardvark")
- **Required Features**: `backreference` - Pattern MUST use backreferences (e.g., `\1`, `\2`) for matching doubled letters
- **Forbidden Features**: `alternation` - Cannot use `|` operator
- **Meta-Constraints**: Must use at least 2 distinct regex features, maximum 12 characters
- **Challenge**: Requires backreferences to match doubled letters while excluding words that start with doubled letters

### Level 2: Complex Nested Bracket Validation - 14 character budget
- **MUST match**: Brackets with 2-3 levels of nesting (e.g., "[[a]]", "[[[b]]]", "[[e[f]]]", "{{{d}}}")
- **MUST NOT match**: Single level brackets "[a]", 4+ levels "[[[[b]]]]", empty brackets "[]", or mismatched brackets
- **Required Features**: `anchor` and `quantifier_range` - Pattern MUST contain `^` or `$` and `{n,m}` quantifiers
- **Forbidden Features**: `word_boundary` - Cannot use `\b`
- **Meta-Constraints**: Must use `anchor` AND `quantifier_range`, maximum 14 characters
- **Challenge**: Requires precise bracket counting with quantifier ranges to match exactly 2-3 levels of nesting

### Level 3: Email Addresses with Valid TLD - 16 character budget
- **MUST match**: Emails with valid TLDs: com, org, net, io, co, dev, ai, biz (e.g., "john@example.com", "alice@test.org", "user@mail.io")
- **MUST NOT match**: Emails with missing TLD, single-letter TLD (like .x), invalid TLDs (like .xyz), or malformed addresses
- **Required Features**: `lookahead` and `character_class` - Pattern MUST use lookahead assertions and character classes
- **Forbidden Features**: `alternation` - Cannot use `|` operator
- **Meta-Constraints**: Must use `lookahead`, maximum 16 characters
- **Challenge**: Requires efficient TLD validation using lookaheads and character classes within tight budget

### Level 4: Semantic Version Numbers - 18 character budget
- **MUST match**: Version numbers starting with lowercase 'v' followed by X.Y.Z format with optional pre-release (e.g., "v1.0.0", "v2.4.6-alpha", "v10.20.30-beta.1")
- **MUST NOT match**: Missing 'v' prefix, uppercase 'V', incomplete versions (e.g., "v1.2"), or invalid formats
- **Required Features**: `anchor` and `backreference` - Pattern MUST use anchors and backreferences
- **Forbidden Features**: `lookahead` - Cannot use lookahead assertions
- **Meta-Constraints**: Must use at least 3 distinct regex features, maximum 18 characters
- **Challenge**: Requires version format validation using anchors and backreferences without lookaheads

### Level 5: Complex Password Validation - 20 character budget
- **MUST contain ALL THREE**: uppercase letter, digit, and special character (@#$%&!)
- **MUST NOT match**: Passwords missing any of these three requirements
- **Required Features**: `lookahead`, `negative_char_class`, and `quantifier_range` - Pattern MUST use multiple lookaheads, negative character classes, and quantifier ranges
- **Forbidden Features**: `alternation` - Cannot use `|` operator
- **Meta-Constraints**: Must use `lookahead`, at least 4 distinct regex features, maximum 20 characters
- **Challenge**: Requires multiple simultaneous validations using lookaheads, negative character classes, and quantifiers

## Advanced Regex Features

The task may require use of (all supported by Python's `re` module):
- **Lookahead Assertions**: `(?=pattern)` (positive), `(?!pattern)` (negative)
- **Lookbehind Assertions**: `(?<=pattern)` (positive), `(?<!pattern)` (negative) - must have fixed width
- **Backreferences**: `\1`, `\2`, etc., or `\g<name>`, `\k<name>` - must reference valid groups
- **Named Groups**: `(?P<name>pattern)`
- **Character Classes**: `[abc]`, `[a-z]`, `[^abc]` (negative character class)
- **Quantifier Ranges**: `{n}`, `{n,m}`, `{n,}` for precise repetition control
- **Anchors**: `^` (start), `$` (end) for full string matching

**Note**: The engine uses Python's `re` module, which does NOT support atomic groups `(?>pattern)` or possessive quantifiers (`*+`, `++`, `?+`, `{n}+`, `{n,m}+`). These features will cause compilation errors if used.
