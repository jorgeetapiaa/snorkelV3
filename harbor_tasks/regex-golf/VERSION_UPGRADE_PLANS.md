# Regex Golf Task - Version Upgrade Plans

This document outlines 5 progressive upgrade versions designed to significantly increase task difficulty for AI agents. Each version builds upon the previous one, adding new constraints, requirements, and complexity.

---

## Version 3: Advanced PCRE Features

### Overview
Adds support for advanced PCRE features including lookahead/lookbehind assertions, backreferences, named groups, and atomic groups. Agents must master these complex regex constructs while still satisfying all existing constraints.

### Key Changes
1. **New Required Features**:
   - `lookahead`: Positive/negative lookahead assertions `(?=...)` and `(?!...)`
   - `lookbehind`: Positive/negative lookbehind assertions `(?<=...)` and `(?<!...)`
   - `backreference`: Numeric or named backreferences `\1`, `\g<name>`
   - `named_group`: Named capturing groups `(?P<name>...)`
   - `atomic_group`: Atomic groups `(?>...)` or possessive quantifiers `*+`, `++`, `?+`

2. **Enhanced Constraint System**:
   - Levels may require specific advanced features
   - Some levels forbid basic features while requiring advanced ones
   - Meta-constraints can specify exact counts of advanced features

3. **New Test Case Structure**:
   - Test cases designed to require advanced features for optimal solutions
   - Some levels have multiple valid solutions but only advanced-feature solutions meet budget

### Additional Rules and Constraints

#### Lookahead/Lookbehind Rules
- **Positive Lookahead** `(?=pattern)`: Asserts that pattern exists ahead without consuming characters
- **Negative Lookahead** `(?!pattern)`: Asserts that pattern does NOT exist ahead
- **Positive Lookbehind** `(?<=pattern)`: Asserts that pattern exists behind (fixed-width)
- **Negative Lookbehind** `(?<!pattern)`: Asserts that pattern does NOT exist behind (fixed-width)
- Lookbehind patterns must have fixed width (no variable-length quantifiers)

#### Backreference Rules
- Numeric backreferences: `\1`, `\2`, etc. refer to capturing groups by order
- Named backreferences: `\g<name>` or `\k<name>` refer to named groups
- Backreferences must reference a valid capturing group defined earlier in the pattern

#### Named Group Rules
- Syntax: `(?P<name>pattern)` creates a named capturing group
- Names must be valid identifiers (alphanumeric and underscore)
- Groups can be referenced by name in backreferences

#### Atomic Group Rules
- Atomic groups `(?>pattern)` prevent backtracking
- Possessive quantifiers: `*+`, `++`, `?+`, `{n}+`, `{n,m}+` are possessive
- Atomic groups can improve performance but change matching behavior

### Success Criteria
1. All Version 2 success criteria apply
2. **Advanced Feature Detection**: Engine validates presence/absence of advanced features
3. **Feature Validation**: Backreferences must reference valid groups
4. **Lookbehind Width**: Lookbehind patterns must have fixed width (validated at compile time)
5. **Named Group Validity**: Named groups must use valid identifiers
6. **Constraint Satisfaction**: All advanced feature constraints must be met

### Additional Resources Required

#### PCRE Advanced Features Documentation
- **Lookahead/Lookbehind**: 
  - `(?=pattern)` - positive lookahead
  - `(?!pattern)` - negative lookahead  
  - `(?<=pattern)` - positive lookbehind (fixed-width only)
  - `(?<!pattern)` - negative lookbehind (fixed-width only)
- **Backreferences**:
  - `\1`, `\2`, etc. - numeric backreferences
  - `\g<name>`, `\k<name>` - named backreferences
- **Named Groups**:
  - `(?P<name>pattern)` - named capturing group
  - `(?P=name)` - reference to named group
- **Atomic Groups**:
  - `(?>pattern)` - atomic group
  - `*+`, `++`, `?+` - possessive quantifiers

#### Example Patterns
- Lookahead: `^(?=.*[A-Z])(?=.*[0-9]).+$` (must contain uppercase AND digit)
- Lookbehind: `(?<=prefix)match` (match only after "prefix")
- Backreference: `(\w+)\s+\1` (repeated word)
- Named group: `(?P<word>\w+)\s+(?P=word)` (repeated word with named group)
- Atomic: `(?>a+)b` (prevents backtracking)

### Engine Modifications Required
- Add detection functions for lookahead, lookbehind, backreferences, named groups, atomic groups
- Validate backreference validity (reference exists)
- Validate lookbehind width constraints
- Update constraint validation to handle advanced features

---

## Version 4: Constraint Dependencies and State Tracking

### Overview
Adds inter-level dependencies where constraints in later levels depend on solutions from earlier levels. Agents must track their solutions and adapt constraints accordingly. Also introduces "constraint chains" where satisfying one constraint unlocks or modifies others.

### Key Changes
1. **Solution-Dependent Constraints**:
   - Later levels reference features used in earlier level solutions
   - Example: "Level 3 must use at least 2 features that were NOT used in Level 1"
   - Example: "Level 4 must use a different approach than Level 2"

2. **Constraint Chains**:
   - Some constraints are conditional: "If you use feature X, then feature Y is forbidden"
   - Constraint unlocking: "Use feature A to unlock the ability to use feature B"
   - Constraint penalties: "Using feature X reduces your budget by 5 characters"

3. **Solution History Tracking**:
   - Engine tracks all solutions submitted across levels
   - Constraints can reference previous solutions
   - Agents must maintain awareness of their solution history

4. **Adaptive Constraints**:
   - Some constraints change based on attempt number
   - Example: "After 3 failed attempts, budget increases by 2 but requires one additional feature"

### Additional Rules and Constraints

#### Solution-Dependent Constraint Types
- **Feature Exclusion**: "Must not use any features used in Level N"
- **Feature Inclusion**: "Must use at least N features from Level M"
- **Pattern Similarity**: "Solution must be structurally different from Level K"
- **Budget Inheritance**: "Budget equals previous level's solution length minus 3"

#### Constraint Chain Rules
- **Conditional Constraints**: `IF feature_X THEN forbidden: feature_Y`
- **Unlocking Constraints**: `REQUIRE feature_A TO UNLOCK feature_B`
- **Penalty Constraints**: `USING feature_X COSTS N_CHARS`
- Chains are evaluated in order and can cascade

#### Adaptive Constraint Rules
- Constraints may modify themselves after N attempts
- Budget adjustments based on performance
- Feature requirements may relax or tighten
- All adaptive changes are logged and displayed

### Success Criteria
1. All Version 3 success criteria apply
2. **Solution History Compliance**: All solution-dependent constraints must be satisfied
3. **Constraint Chain Resolution**: All constraint chains must be properly resolved
4. **Adaptive Constraint Handling**: Must satisfy constraints as they adapt
5. **History Awareness**: Solutions must account for all previous level solutions
6. **Chain Validation**: Engine validates constraint chains are logically consistent

### Additional Resources Required

#### Constraint Dependency Documentation
- **Solution References**: How to reference previous level solutions
  - `LEVEL_N.features` - features used in level N
  - `LEVEL_N.length` - solution length for level N
  - `LEVEL_N.pattern` - actual regex pattern (for structural analysis)
- **Constraint Syntax**:
  - `exclude_features_from(LEVEL_N)` - cannot use features from level N
  - `require_features_from(LEVEL_N, MIN_COUNT)` - must use N features from level N
  - `different_structure_than(LEVEL_N)` - must have different pattern structure
  - `budget_from(LEVEL_N, OFFSET)` - budget derived from level N solution

#### Constraint Chain Examples
- `IF alternation THEN forbidden: word_boundary` - if using alternation, word boundaries forbidden
- `REQUIRE character_class TO UNLOCK lookahead` - must use character class to use lookahead
- `USING backreference COSTS 3` - each backreference reduces budget by 3

#### Adaptive Constraint Examples
- After 5 attempts: budget increases by 2, but requires one additional feature
- After 10 attempts: one forbidden feature becomes allowed, but budget decreases by 5
- Adaptive changes are announced: "Constraint update: Budget increased to X due to attempts"

### Engine Modifications Required
- Track solution history across levels
- Implement constraint dependency resolution
- Implement constraint chain evaluation
- Implement adaptive constraint system
- Display constraint dependencies and chains clearly
- Validate constraint chains for logical consistency

---

## Version 5: Hidden Test Cases and Generalization Requirements

### Overview
Introduces hidden test cases that are not shown to the agent. Agents must generalize their solutions beyond the visible examples. Also adds "validation rounds" where solutions are tested against additional secret test cases after initial success.

### Key Changes
1. **Hidden Test Cases**:
   - Each level shows only a subset of positive/negative examples
   - Additional examples are kept secret and tested after solution submission
   - Solutions must generalize to unseen examples

2. **Multi-Round Validation**:
   - After passing visible test cases, solution enters validation rounds
   - Each validation round tests against different hidden test sets
   - Must pass all validation rounds to complete level

3. **Generalization Scoring**:
   - Solutions are scored on generalization quality
   - Overfitting penalties: solutions that are too specific fail hidden tests
   - Underfitting penalties: solutions that are too general may violate constraints

4. **Progressive Disclosure**:
   - After each failed validation round, one hidden test case is revealed
   - Agents can refine solutions based on revealed failures
   - Maximum of 3 hidden test cases revealed per level

### Additional Rules and Constraints

#### Hidden Test Case Rules
- **Visible Set**: Shown to agent (typically 60-80% of total test cases)
- **Hidden Set**: Not shown, tested during validation (20-40% of total)
- **Validation Rounds**: 2-3 rounds per level, each with different hidden subsets
- **Revelation**: After validation failure, one counterexample is revealed

#### Generalization Requirements
- Solutions must not overfit to visible examples
- Solutions must capture underlying pattern, not memorize examples
- Pattern-based solutions preferred over literal alternation of examples
- Solutions tested against adversarial hidden cases designed to catch overfitting

#### Validation Round Rules
- **Round 1**: Tests against hidden positive examples (must match all)
- **Round 2**: Tests against hidden negative examples (must reject all)
- **Round 3**: Tests against edge cases and boundary conditions
- All rounds must pass for level completion

### Success Criteria
1. All Version 4 success criteria apply
2. **Hidden Test Compliance**: Solutions must pass all hidden test cases
3. **Validation Round Success**: Must pass all validation rounds (typically 2-3 rounds)
4. **Generalization Quality**: Solutions must generalize beyond visible examples
5. **Overfitting Prevention**: Solutions that overfit to visible examples fail
6. **Progressive Refinement**: Can refine solutions based on revealed failures (max 3 revelations)

### Additional Resources Required

#### Generalization Strategy Documentation
- **Pattern Extraction**: Identify underlying patterns in examples
- **Feature Abstraction**: Use character classes, quantifiers, etc. instead of literals
- **Avoid Overfitting**: Don't create solutions that only work for shown examples
- **Test-Driven Refinement**: Use revealed failures to improve generalization

#### Validation Round Information
- **Round Structure**: Each level has 2-3 validation rounds
- **Round Types**: 
  - Positive validation (hidden positives)
  - Negative validation (hidden negatives)
  - Edge case validation (boundary conditions)
- **Failure Handling**: One counterexample revealed per failure, max 3 total

#### Example Overfitting Patterns to Avoid
- Literal alternation of all visible examples: `^(ex1|ex2|ex3)$`
- Position-specific character matching that only works for shown examples
- Solutions that rely on exact lengths of visible examples

### Engine Modifications Required
- Implement hidden test case system
- Implement multi-round validation
- Implement progressive disclosure (reveal failures)
- Add generalization scoring/validation
- Track validation round results
- Display validation round progress and failures

---

## Version 6: Performance Constraints and Complexity Scoring

### Overview
Adds performance constraints requiring regex patterns to compile and match within time limits. Also introduces complexity scoring where solutions are evaluated on multiple metrics (length, feature count, compilation time, matching time, backtracking depth). Agents must optimize across multiple dimensions.

### Key Changes
1. **Performance Constraints**:
   - Maximum compilation time per regex
   - Maximum matching time per test case
   - Maximum total execution time across all test cases
   - Catastrophic backtracking detection and prevention

2. **Complexity Scoring System**:
   - Solutions scored on multiple dimensions:
     - Pattern length (shorter is better)
     - Feature count (balanced - not too few, not too many)
     - Compilation time (faster is better)
     - Matching time (faster is better)
     - Backtracking depth (shallower is better)
   - Must achieve minimum scores in all dimensions

3. **Backtracking Limits**:
   - Maximum backtracking steps allowed
   - Catastrophic backtracking patterns are forbidden
   - Solutions must use atomic groups or possessive quantifiers to prevent backtracking

4. **Performance Testing**:
   - Each solution tested against performance benchmarks
   - Large test sets (100+ examples) to stress test performance
   - Time limits enforced strictly

### Additional Rules and Constraints

#### Performance Constraint Rules
- **Compilation Time**: Must compile in < 10ms
- **Matching Time**: Each test case must match in < 5ms
- **Total Time**: All test cases combined must complete in < 500ms
- **Backtracking Steps**: Maximum 10,000 backtracking steps per match
- Violations cause immediate failure

#### Complexity Scoring Rules
- **Length Score**: `100 - (length / budget * 100)` - shorter patterns score higher
- **Feature Score**: `50 + (feature_count - min_features) * 10` - balanced feature usage
- **Compilation Score**: `100 - (compile_time_ms / 10 * 100)` - faster compilation scores higher
- **Matching Score**: `100 - (avg_match_time_ms / 5 * 100)` - faster matching scores higher
- **Backtracking Score**: `100 - (max_backtrack_steps / 100)` - less backtracking scores higher
- **Minimum Scores**: Must achieve at least 60 points in each dimension

#### Catastrophic Backtracking Prevention
- Patterns like `(a+)+b` against `aaaaaaaaac` cause catastrophic backtracking
- Must use atomic groups or possessive quantifiers: `(?>a+)+b` or `a++b`
- Engine detects and rejects catastrophic patterns

### Success Criteria
1. All Version 5 success criteria apply
2. **Performance Compliance**: All performance constraints must be met
3. **Complexity Scores**: Must achieve minimum scores in all complexity dimensions
4. **Backtracking Limits**: Must not exceed backtracking step limits
5. **Catastrophic Prevention**: Must prevent catastrophic backtracking patterns
6. **Benchmark Success**: Must pass performance benchmarks on large test sets

### Additional Resources Required

#### Performance Optimization Documentation
- **Atomic Groups**: Use `(?>pattern)` to prevent backtracking
- **Possessive Quantifiers**: Use `*+`, `++`, `?+` instead of `*`, `+`, `?`
- **Efficient Patterns**: Prefer character classes over alternation when possible
- **Avoid Nested Quantifiers**: Patterns like `(a+)+` can cause catastrophic backtracking

#### Complexity Scoring Details
- **Scoring Formula**: Each dimension scored 0-100, minimum 60 required
- **Trade-offs**: Shorter patterns may be harder to read, faster patterns may be longer
- **Optimization Strategy**: Balance all dimensions, don't optimize single dimension

#### Backtracking Detection
- **Catastrophic Patterns**: Nested quantifiers on overlapping patterns
- **Prevention**: Atomic groups, possessive quantifiers, careful alternation design
- **Testing**: Engine tests against adversarial inputs designed to trigger backtracking

#### Performance Benchmarking
- **Test Set Sizes**: 100+ examples per level for performance testing
- **Time Measurement**: Microsecond precision timing
- **Backtracking Measurement**: Step counting during matching

### Engine Modifications Required
- Implement performance timing (compilation, matching)
- Implement backtracking step counting
- Implement catastrophic backtracking detection
- Implement complexity scoring system
- Add performance benchmark test sets
- Display performance metrics and scores
- Enforce performance constraints strictly

---

## Version 7: Multi-Pass Validation and Adversarial Testing

### Overview
The most challenging version. Adds multiple validation passes with adversarial test case generation, regex fuzzing, and solution robustness requirements. Solutions must withstand adversarial inputs and edge cases across multiple validation phases.

### Key Changes
1. **Multi-Pass Validation System**:
   - **Pass 1**: Standard test cases (visible + hidden)
   - **Pass 2**: Adversarial test case generation (fuzzing)
   - **Pass 3**: Edge case testing (boundary conditions, Unicode, special characters)
   - **Pass 4**: Performance stress testing (large inputs, many matches)
   - **Pass 5**: Robustness testing (malformed inputs, unexpected patterns)
   - All passes must succeed

2. **Adversarial Test Generation**:
   - Engine generates adversarial test cases designed to break solutions
   - Tests solutions against inputs that are "close" to positive/negative examples
   - Uses fuzzing techniques to find edge cases
   - Solutions must maintain correctness under adversarial conditions

3. **Robustness Requirements**:
   - Solutions must handle Unicode characters correctly
   - Solutions must handle special characters and escape sequences
   - Solutions must not break on unexpected input formats
   - Solutions must maintain performance under stress

4. **Solution Stability**:
   - Solutions tested multiple times to ensure consistency
   - Non-deterministic solutions are rejected
   - Solutions must produce identical results across runs

5. **Comprehensive Validation**:
   - Each level has 5 validation passes
   - Each pass has different failure modes
   - Must pass all passes to complete level
   - Detailed failure reports for each pass

### Additional Rules and Constraints

#### Multi-Pass Validation Rules
- **Pass 1 - Standard**: Visible + hidden test cases (from Version 5)
- **Pass 2 - Adversarial**: Fuzzed test cases, near-misses, adversarial examples
- **Pass 3 - Edge Cases**: Unicode, special chars, empty strings, very long strings, boundary conditions
- **Pass 4 - Performance**: Large test sets (1000+ examples), performance benchmarks
- **Pass 5 - Robustness**: Malformed inputs, unexpected patterns, stress testing
- **Pass Order**: Sequential, must pass each before proceeding
- **Failure Handling**: Detailed reports per pass, can retry after fixes

#### Adversarial Test Generation Rules
- **Fuzzing**: Random mutations of positive/negative examples
- **Near-Misses**: Examples that differ by 1-2 characters from positives/negatives
- **Boundary Testing**: Examples at decision boundaries
- **Adversarial Examples**: Specifically crafted to exploit common regex weaknesses
- **Generation Count**: 50-100 adversarial examples per level

#### Robustness Requirements
- **Unicode Support**: Must handle Unicode characters correctly (if applicable)
- **Special Characters**: Must handle regex metacharacters in input strings
- **Escape Sequences**: Must handle escaped characters correctly
- **Empty Strings**: Must handle empty input correctly
- **Very Long Strings**: Must handle strings up to 10,000 characters
- **Consistency**: Must produce identical results across multiple runs

#### Solution Stability Rules
- **Determinism**: Solutions must be deterministic (same input → same output)
- **Reproducibility**: Results must be reproducible across engine restarts
- **No Randomness**: Solutions cannot rely on random or non-deterministic behavior
- **Stability Testing**: Each solution tested 10 times, must produce identical results

### Success Criteria
1. All Version 6 success criteria apply
2. **Multi-Pass Success**: Must pass all 5 validation passes for each level
3. **Adversarial Robustness**: Must maintain correctness under adversarial testing
4. **Edge Case Handling**: Must handle all edge cases correctly
5. **Performance Under Stress**: Must maintain performance with large test sets
6. **Robustness**: Must handle malformed/unexpected inputs gracefully
7. **Solution Stability**: Must produce consistent, reproducible results
8. **Comprehensive Validation**: Must satisfy all validation requirements

### Additional Resources Required

#### Adversarial Testing Documentation
- **Fuzzing Techniques**: How adversarial examples are generated
- **Common Weaknesses**: Regex patterns that fail under adversarial testing
  - Overly specific patterns
  - Insufficient boundary checking
  - Performance vulnerabilities
  - Unicode handling issues
- **Defense Strategies**: How to create robust regex patterns

#### Edge Case Documentation
- **Unicode**: Handling multi-byte characters, combining characters, emoji
- **Special Characters**: Regex metacharacters in input: `.`, `*`, `+`, `?`, `[`, `]`, `(`, `)`, `{`, `}`, `|`, `^`, `$`, `\`
- **Empty Strings**: Edge case of zero-length input
- **Very Long Strings**: Performance and memory considerations
- **Boundary Conditions**: Strings at exact length limits, single characters, etc.

#### Robustness Best Practices
- **Defensive Patterns**: Use anchors, word boundaries to prevent partial matches
- **Escape Handling**: Properly escape special characters in character classes
- **Unicode Awareness**: Use Unicode-aware character classes when needed
- **Performance**: Avoid patterns that degrade with input length
- **Testing**: Test against edge cases during development

#### Multi-Pass Validation Details
- **Pass Structure**: Each pass has specific test sets and failure modes
- **Pass Dependencies**: Later passes only run if earlier passes succeed
- **Failure Reports**: Detailed information about which test cases failed and why
- **Retry Logic**: Can refine solutions and retry after seeing failure reports

### Engine Modifications Required
- Implement multi-pass validation system (5 passes)
- Implement adversarial test case generation (fuzzing)
- Implement edge case test generation
- Implement robustness testing
- Implement solution stability testing (multiple runs)
- Add comprehensive failure reporting per pass
- Add Unicode and special character handling
- Add performance stress testing infrastructure
- Display pass-by-pass progress and results

---

## Summary of Difficulty Progression

| Version | Key Difficulty Factors | Estimated Agent Success Rate |
|---------|----------------------|----------------------------|
| **Version 2** (Current) | Basic constraints, feature requirements | ~80-90% |
| **Version 3** | Advanced PCRE features, complex syntax | ~50-60% |
| **Version 4** | State tracking, constraint dependencies | ~30-40% |
| **Version 5** | Hidden test cases, generalization | ~20-30% |
| **Version 6** | Performance optimization, complexity | ~10-20% |
| **Version 7** | Multi-pass validation, adversarial testing | ~5-10% |

### Difficulty Factors Breakdown

1. **Version 3** increases difficulty by requiring mastery of advanced regex features that many agents may not be familiar with.

2. **Version 4** adds cognitive load by requiring agents to track state across levels and resolve complex constraint dependencies.

3. **Version 5** forces agents to generalize rather than memorize, requiring deeper pattern understanding.

4. **Version 6** adds optimization challenges across multiple dimensions, requiring agents to balance trade-offs.

5. **Version 7** is the most challenging, requiring solutions that are robust, performant, and correct under adversarial conditions.

Each version builds upon the previous, so Version 7 includes all challenges from Versions 2-6 plus additional adversarial and robustness requirements.

