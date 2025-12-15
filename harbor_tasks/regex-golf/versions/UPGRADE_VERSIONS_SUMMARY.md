# Regex Golf Task - Upgrade Versions Summary

This document summarizes the base version and 5 upgrade versions of the Regex Golf task, ordered by increasing difficulty.

## Base Version

**File**: `instruction.md` (root level)

**Difficulty**: Easy to Medium

**Key Features**:
- 5 levels with basic regex patterns
- Character budgets: 10, 12, 15, 18, 20 characters
- Progressive introduction of regex features (literals → character classes → quantifiers → anchors/alternation → complex sets)
- Simple matching requirements
- Iterative feedback system

**Target Audience**: Agents with basic regex knowledge

---

## Version 1: Tighter Budgets & Complex Patterns

**File**: `versions/v1-tighter-budgets/instruction.md`

**Difficulty**: Medium to Hard

**Key Changes**:
- Character budgets reduced by 20-30%: 8, 10, 12, 15, 16 characters
- Each level requires combining at least 2 different regex features
- More sophisticated patterns required
- Feature validation: Engine checks that required features are present

**Difficulty Increase**: Budget constraints force optimization and feature combination

**New Requirements**:
- Level 1: Must use character classes OR alternation (minimum 2 features)
- Level 2: Must use character classes AND (quantifiers OR anchors)
- Level 3: Must use quantifiers with ranges AND character classes AND anchors
- Level 4: Must use anchors AND alternation AND (quantifiers OR word boundaries)
- Level 5: Must use at least 3 different features

---

## Version 2: Multiple Constraints Per Level

**File**: `versions/v2-multiple-constraints/instruction.md`

**Difficulty**: Hard

**Key Changes**:
- Each level specifies **required features** that MUST be present
- Each level may specify **forbidden features** that MUST NOT be present
- **Meta-constraints**: Combined requirements (e.g., "under X chars AND use feature Y")
- Constraint validation happens before matching tests

**Difficulty Increase**: Agents must satisfy multiple simultaneous constraints beyond matching

**New Requirements**:
- Level 1: Required - character class; Forbidden - alternation (or use a custom rule that fits the current data better)
- Level 2: Required - quantifier range AND anchor; Forbidden - word boundary (or use a custom rule that fits the current data better)
- Level 3: Required - negative character class; Forbidden - simple alternation (or use a custom rule that fits the current data better)
- Level 4: Required - word boundary AND alternation; Forbidden - anchors only (or use a custom rule that fits the current data better)
- Level 5: Meta-constraint - under 18 chars AND alternation AND 3+ features (or use a custom rule that fits the current data better)

**Constraint Types**:
1. Required features (must be present)
2. Forbidden features (must NOT be present)
3. Meta-constraints (combined requirements)

---

## Version 3: Adaptive Difficulty & Performance-Based Budgets

**File**: `versions/v3-adaptive-difficulty/instruction.md`

**Difficulty**: Hard to Very Hard

**Key Changes**:
- Initial budgets reduced by 25%: 8, 9, 12, 14, 15 characters
- **Adaptive budget system**: Budgets adjust based on performance
  - 3+ failures → budget increases by +2 chars
  - Quick success (< 2 attempts) → next level budget decreases by -1 char
  - 5+ failures → budget increases by +3 chars
- **Random test case generation** (seed 42 for reproducibility)
- **Performance tracking**: Attempts, time, budget adjustments
- Maximum 10 attempts per level

**Difficulty Increase**: Dynamic difficulty that adapts to agent performance, making it harder for quick solvers and easier for struggling agents

**Adaptive Behavior**:
- Struggling agents get help (budget increases)
- Quick solvers face harder challenges (budget decreases)
- Random test cases prevent hardcoded solutions

---

## Version 4: Multi-Level Dependencies & Cumulative Constraints

**File**: `versions/v4-dependencies/instruction.md`

**Difficulty**: Very Hard

**Key Changes**:
- **Dependency system**: Later levels depend on concepts from earlier levels
- **Pattern evolution**: Solutions must demonstrate progression and reuse
- **Consistency validation**: Engine validates solution coherence across levels
- **Cumulative knowledge**: Each level builds upon previous solutions

**Difficulty Increase**: Agents must understand and reuse concepts from earlier levels, not just solve independently

**Dependency Graph**:
- Level 1: Independent (foundation)
- Level 2: Depends on Level 1 (must build upon Level 1 pattern)
- Level 3: Independent but compatible with Levels 1-2
- Level 4: Depends on Levels 2 and 3 (must combine techniques)
- Level 5: Depends on all previous levels (must demonstrate mastery)

**Validation**:
- Pattern concept detection
- Concept reuse checking
- Pattern evolution validation
- Consistency checking across all levels

---

## Version 5: Advanced PCRE Features & Expert Patterns

**File**: `versions/v5-advanced-pcre/instruction.md`

**Difficulty**: Expert

**Key Changes**:
- **Advanced PCRE features required**: Lookaheads, lookbehinds, backreferences, non-capturing groups, possessive quantifiers
- **Very tight budgets**: 8, 20, 25, 18, 35 characters
- **Complex patterns**: Balanced parentheses, palindromes, email validation, password complexity
- **Feature validation**: Engine validates advanced feature usage

**Difficulty Increase**: Requires expert-level regex knowledge and optimal pattern construction

**Required Features Per Level**:
- Level 1: Backreferences `\1`, `\2`, etc. (doubled characters)
- Level 2: Lookaheads `(?=...)` or `(?!...)` (multiple conditions)
- Level 3: Lookbehinds `(?<=...)` or `(?<!...)` (context-dependent)
- Level 4: Non-capturing groups `(?:...)` (efficient alternation)
- Level 5: At least 2 advanced features combined

**Complex Patterns**:
- Doubled characters using backreferences
- Multiple simultaneous conditions using lookaheads
- Context-dependent matching using lookbehinds
- Balanced structures using non-capturing groups
- Combined advanced features for expert challenges

---

## Difficulty Progression Summary

| Version | Difficulty | Key Challenge | Budget Strategy |
|---------|-----------|---------------|-----------------|
| Base | Easy-Medium | Basic regex patterns | Standard budgets (10-20) |
| V1 | Medium-Hard | Feature combination | Reduced budgets (8-16) |
| V2 | Hard | Multiple constraints | Standard budgets + constraints |
| V3 | Hard-Very Hard | Adaptive difficulty | Dynamic budgets (8-15, adjusts) |
| V4 | Very Hard | Cumulative knowledge | Standard budgets + dependencies |
| V5 | Expert | Advanced PCRE features | Very tight budgets (8-35) |

## Implementation Notes

### Common Elements Across All Versions

1. **Engine Interface**: All versions use `/app/regex_golf_engine.py`
2. **Output Format**: All versions output to `/app/solutions.txt` with format `LEVEL:REGEX`
3. **PCRE Compatibility**: All versions require valid PCRE syntax
4. **Iterative Feedback**: All versions provide immediate feedback on submissions
5. **Anti-Tampering**: All versions verify engine and input file integrity

### Version-Specific Enhancements

- **V1**: Feature validation, tighter budgets
- **V2**: Constraint validation (required/forbidden features)
- **V3**: Performance tracking, adaptive budgets, random test cases
- **V4**: Dependency validation, consistency checking
- **V5**: Advanced feature validation, complex pattern requirements

### Testing Considerations

Each version requires:
- Test file: `tests/test_outputs.py`
- Validation of output format
- Validation of regex patterns against test cases
- Validation of character budgets
- Version-specific validations (features, constraints, dependencies, etc.)

## Usage Recommendations

- **Base Version**: Start here for basic regex golf challenge
- **V1**: Use when testing optimization and feature combination skills
- **V2**: Use when testing constraint satisfaction abilities
- **V3**: Use when testing adaptive problem-solving under dynamic conditions
- **V4**: Use when testing cumulative learning and pattern reuse
- **V5**: Use for expert-level regex mastery evaluation

