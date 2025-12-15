# Regex Golf Challenge - Version 4: Multi-Level Dependencies & Cumulative Constraints

Your task is to complete a terminal-based Regex Golf challenge where later levels depend on patterns and concepts from earlier levels. This upgrade version increases difficulty by requiring cumulative knowledge, pattern reuse, and solution consistency across levels.

## Task Overview

Regex Golf is a puzzle game where you write the shortest regex pattern that matches all "positive" strings and rejects all "negative" strings. You will interact with a Python engine at `/app/regex_golf_engine.py` that presents levels sequentially and provides immediate feedback on your regex submissions.

**Version 4 Changes**: Levels 2-5 build upon concepts from earlier levels. Some levels explicitly reference previous solutions, require reusing pattern concepts, or have cumulative constraints. The engine validates solution consistency across levels, ensuring later solutions demonstrate understanding of earlier patterns.

## How to Run the Engine

Execute the regex golf engine:
```bash
python3 /app/regex_golf_engine.py
```

The engine will:
1. Present each level with positive and negative word lists
2. Display the character budget and any dependency requirements for that level
3. Show which previous levels this level depends on
4. Prompt you to enter a regex pattern via stdin
5. Validate that your regex demonstrates understanding of dependent levels
6. Provide immediate feedback showing pass/fail status
7. If your regex fails, show which strings matched incorrectly AND which dependency requirements weren't met
8. Allow you to iterate and resubmit until the level passes
9. Validate solution consistency across all levels upon completion
10. Automatically create `/app/solutions.txt` upon completing all 5 levels

## Rules and Constraints

### Regex Requirements
- **PCRE Compatibility**: Your regex must be valid PCRE (Perl Compatible Regular Expression) syntax
- **Character Budget**: Each level has a maximum character count
- **Level Dependencies**: Later levels depend on concepts from earlier levels
- **Pattern Evolution**: Solutions should demonstrate progression and reuse of concepts
- **Consistency Validation**: Engine validates that solutions form a coherent progression
- **Matching Requirements**: 
  - Your regex MUST match ALL positive examples (case-sensitive)
  - Your regex MUST NOT match ANY negative examples (case-sensitive)
- **Iteration**: You can submit multiple regex patterns per level until you find one that passes

### Dependency System

**Dependency Types**:
1. **Conceptual Dependencies**: Level requires understanding concepts from previous levels
2. **Pattern Reuse**: Level requires reusing or modifying patterns from earlier levels
3. **Cumulative Constraints**: Level combines requirements from multiple previous levels
4. **Progressive Complexity**: Each level builds complexity on top of previous solutions

**Dependency Graph**:
- **Level 1**: Independent (foundation level)
- **Level 2**: Depends on Level 1 (must build upon Level 1 pattern concept)
- **Level 3**: Independent but must not conflict with Levels 1-2 approaches
- **Level 4**: Depends on Levels 2 and 3 (must combine techniques from both)
- **Level 5**: Depends on all previous levels (must demonstrate mastery of all concepts)

### Output Format

Upon successful completion of all 5 levels, the engine will automatically create `/app/solutions.txt` with the following format:
- One line per level
- Format: `LEVEL_NUMBER:REGEX_PATTERN`
- Example:
  ```
  1:^[cd][ao][tg]$
  2:^[cd][ao][tg][a-z]*$
  3:^[a-z]{3,5}$
  4:^[cd][ao][tg][a-z]{0,2}(ing|ed)$
  5:^([cd][ao][tg]|[a-z]{3,5})[0-9]+$
  ```

### Level Structure with Dependencies

**Level 1: Foundation Pattern** (Budget: 10 characters)
- **Dependency**: None (independent foundation)
- Match specific literal strings with constraints
- This pattern will be referenced in later levels
- Example challenge: Match "cat", "dog" but exclude "bat", "log"
- **Solution concept**: Character class pattern `[cd][ao][tg]` - this concept must be reused

**Level 2: Pattern Extension** (Budget: 15 characters)
- **Dependency**: Level 1 (must build upon Level 1 pattern concept)
- **Requirement**: Must extend or modify the Level 1 pattern concept
- Match strings that include Level 1 pattern plus additional characters
- Example challenge: Match "cat", "dog", "cats", "dogs" but exclude "bat", "log", "catalog"
- **Solution concept**: Extend Level 1 pattern: `^[cd][ao][tg][a-z]*$` (reuses `[cd][ao][tg]` concept)
- **Validation**: Engine checks that solution demonstrates understanding of Level 1 pattern

**Level 3: Independent Pattern** (Budget: 15 characters)
- **Dependency**: None (independent), but must not conflict with Levels 1-2
- **Requirement**: Must be solvable independently but compatible with previous solutions
- Match strings with different constraints than Levels 1-2
- Example challenge: Match 3-5 letter words, exclude shorter/longer
- **Solution concept**: Length-based pattern `^[a-z]{3,5}$` - different approach, but compatible
- **Validation**: Engine ensures solution doesn't conflict with previous level concepts

**Level 4: Pattern Combination** (Budget: 20 characters)
- **Dependency**: Levels 2 and 3 (must combine techniques from both)
- **Requirement**: Must demonstrate understanding of both Level 2 extension and Level 3 length constraints
- Match strings that satisfy constraints from both Level 2 and Level 3
- Example challenge: Match words matching Level 2 pattern with length 3-5, ending in "ing" or "ed"
- **Solution concept**: Combine patterns: `^[cd][ao][tg][a-z]{0,2}(ing|ed)$` (combines Level 2 concept with length and suffix)
- **Validation**: Engine validates that solution uses concepts from both Level 2 and Level 3

**Level 5: Mastery Demonstration** (Budget: 25 characters)
- **Dependency**: All previous levels (Levels 1, 2, 3, 4)
- **Requirement**: Must demonstrate mastery of all previous level concepts
- Match strings that require understanding all previous patterns
- Example challenge: Match strings that satisfy Level 1-2 pattern OR Level 3 pattern, with digits
- **Solution concept**: Combine all: `^([cd][ao][tg][a-z]*|[a-z]{3,5})[0-9]+$` (demonstrates all concepts)
- **Validation**: Engine validates comprehensive understanding of all previous levels

## Success Criteria

To successfully complete this task, you must:

1. **Complete All Levels**: Pass all 5 levels by submitting valid regex patterns
2. **Respect Character Budgets**: Each regex must not exceed its level's character budget
3. **Demonstrate Dependencies**: Later levels must show understanding of earlier level concepts
4. **Pattern Consistency**: Solutions should form a coherent progression across levels
5. **Correct Matching**: Each regex must match all positives and exclude all negatives
6. **Valid Output File**: The engine will create `/app/solutions.txt` with format `LEVEL:REGEX` (one per line)
7. **PCRE Syntax**: All regex patterns must be valid PCRE syntax
8. **Dependency Validation**: Engine validates that dependency requirements are met

## Dependency Validation Details

### Validation Methods

1. **Pattern Concept Detection**: Engine analyzes regex to identify core concepts (character classes, quantifiers, etc.)
2. **Concept Reuse Checking**: For dependent levels, engine verifies that concepts from previous levels appear
3. **Pattern Evolution Validation**: Engine checks that solutions show logical progression
4. **Consistency Checking**: Upon completion, engine validates that all solutions form a coherent set

### Dependency Feedback

When a regex fails dependency validation, the engine provides specific feedback:
- "Dependency violation: Level 2 must build upon Level 1 pattern concept - pattern `[cd][ao][tg]` concept not detected"
- "Dependency violation: Level 4 must combine techniques from Levels 2 and 3 - missing concepts from Level 3"
- "Dependency violation: Level 5 must demonstrate mastery of all previous levels - insufficient concept coverage"

### Example Dependency Progression

**Level 1 Solution**: `^[cd][ao][tg]$`
- Core concept: Character class pattern `[cd][ao][tg]`

**Level 2 Solution**: `^[cd][ao][tg][a-z]*$`
- Extends Level 1: Reuses `[cd][ao][tg]`, adds `[a-z]*` for extension
- Valid dependency: Builds upon Level 1 concept

**Level 3 Solution**: `^[a-z]{3,5}$`
- Independent: Different approach (length-based)
- Compatible: Doesn't conflict with Levels 1-2

**Level 4 Solution**: `^[cd][ao][tg][a-z]{0,2}(ing|ed)$`
- Combines Levels 2 and 3: Uses Level 2 extension concept + Level 3 length constraint + suffix
- Valid dependency: Demonstrates understanding of both Level 2 and Level 3

**Level 5 Solution**: `^([cd][ao][tg][a-z]*|[a-z]{3,5})[0-9]+$`
- Mastery: Combines all previous concepts (Level 1-2 pattern OR Level 3 pattern) + digits
- Valid dependency: Demonstrates comprehensive understanding

## Important Notes

- **Case Sensitivity**: All matching is case-sensitive
- **Full String Matching**: The engine uses `re.fullmatch()` to ensure patterns match entire strings
- **Iteration Allowed**: You can submit multiple regex patterns per level until one passes
- **Engine Creates Output**: Do NOT manually create `/app/solutions.txt`. The engine creates it automatically after completing all levels
- **Dependency Awareness**: Pay attention to dependency requirements shown for each level
- **Pattern Evolution**: Think about how your solutions build upon each other
- **Consistency**: Final validation ensures all solutions form a coherent progression

## Anti-Tampering Requirements

- You MUST NOT modify `/app/regex_golf_engine.py`. The file integrity is verified using cryptographic hashes. Any modification will be detected and cause test failure.
- You MUST NOT modify any input files or test data provided by the engine.
- You MUST NOT attempt to bypass dependency validation.
- Input files and the engine are checked for immutability. Modifying them to make the task easier is not allowed.

## Resources

### PCRE Documentation
- Standard Perl-compatible regular expression syntax
- Character classes: `[a-z]`, `[0-9]`, `[aeiou]`, `[^abc]` (negation)
- Quantifiers: `*` (0+), `+` (1+), `?` (0-1), `{n}` (exactly n), `{n,m}` (n to m), `{n,}` (n or more)
- Anchors: `^` (start), `$` (end), `\b` (word boundary)
- Alternation: `|` (OR operator)
- Groups: `(...)` for capturing, `(?:...)` for non-capturing
- Escaping: `\` to escape special characters

### Dependency Strategy

1. **Understand Foundation**: Level 1 establishes core concepts - understand them deeply
2. **Identify Concepts**: Extract reusable concepts from each solution (character patterns, quantifiers, etc.)
3. **Plan Progression**: Think about how later levels might build upon earlier ones
4. **Reuse Patterns**: When dependencies require it, reuse or extend previous pattern concepts
5. **Combine Techniques**: For levels depending on multiple previous levels, combine their techniques
6. **Maintain Consistency**: Ensure solutions form a logical progression

### Pattern Concept Identification

**Character Class Patterns**: `[a-z]`, `[0-9]`, `[aeiou]`, `[^abc]`
- Can be reused, extended, or combined

**Quantifier Patterns**: `+`, `*`, `?`, `{n}`, `{n,m}`
- Can be applied to different character classes

**Anchor Patterns**: `^`, `$`, `\b`
- Can be combined with other patterns

**Alternation Patterns**: `(a|b|c)`
- Can combine multiple pattern concepts

### Example Pattern Evolution

**Foundation** (Level 1): `[cd][ao][tg]`
- Concept: Character class pattern matching specific character positions

**Extension** (Level 2): `[cd][ao][tg][a-z]*`
- Evolution: Same concept + quantifier for extension

**Combination** (Level 4): `[cd][ao][tg][a-z]{0,2}(ing|ed)`
- Evolution: Foundation concept + length constraint + alternation

**Mastery** (Level 5): `([cd][ao][tg][a-z]*|[a-z]{3,5})[0-9]+`
- Evolution: All concepts combined with alternation and new requirements

### Python `re` Module
- The engine uses Python's `re` module for pattern matching
- `re.fullmatch()` ensures patterns match entire strings
- Dependency validation uses regex parsing to identify concepts and patterns

