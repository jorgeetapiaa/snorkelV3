# Regex Golf Constraint Analysis

This document summarizes the analysis of feasible regex solutions for each level and the constraints determined.

## Analysis Methodology

1. Generated multiple regex pattern candidates using various strategies:
   - Literal alternation
   - Character classes (per position, ranges)
   - Quantifiers (with ranges)
   - Anchors
   - Word boundaries
   - Negative character classes
   - Combinations of above

2. Tested all candidates against includes/excludes
3. Analyzed feature usage across valid solutions
4. Determined constraints that are:
   - Achievable (at least one solution exists)
   - Challenging (not trivial)
   - Progressive (difficulty increases)

## Results by Level

### Level 1
**Test Data:**
- Includes: `["QSw", "CIi8KY", "9MmwCmP", "qjd5", "e5zB"]`
- Excludes: `["ciiky", "qjd", "mmwcmp", "qsw", "ezb"]`

**Analysis:**
- Found 6 valid solutions
- Feature usage:
  - character_class: 50% (3/6)
  - alternation: 66.7% (4/6)
  - anchor: 83.3% (5/6)

**Constraints Chosen:**
- Required: `character_class`
- Forbidden: `alternation`
- **Rationale**: Forces use of character classes instead of simple alternation. Example solution: `^.*[A-Z0-9].*$`

**Valid Solutions:** 2

---

### Level 2
**Test Data:**
- Includes: `["pEx1z", "hZub9", "P32qG", "ULXLaPK", "OT85oWH"]`
- Excludes: `["ULXLAPK", "ulxlapk", "PEX1Z", "hzub9", "HZUB9", "pex1z", "OT85OWH", "ot85owh"]`

**Analysis:**
- Found 6 valid solutions
- Feature usage:
  - alternation: 100% (6/6)
  - anchor: 83.3% (5/6)
  - quantifier_range: 33.3% (2/6)
  - word_boundary: 33.3% (2/6)

**Constraints Chosen:**
- Required: `anchor`, `quantifier_range`
- Forbidden: `word_boundary`
- **Rationale**: Requires combining anchors with quantifier ranges, and forbids word boundaries. Example solution: `^.*[A-Z].{1,30}[a-z].*$|^.*[a-z].{1,30}[A-Z].*$`

**Valid Solutions:** 2

---

### Level 3
**Test Data:**
- Includes: `["djNzGz", "PgS", "rNA", "F5BRkk", "hT5P"]`
- Excludes: `["F5BRk5", "pgs", "Pg5", "PGS", "RNA", "rna", "HT5P", "ht5p"]`

**Analysis:**
- Found 3 valid solutions
- Feature usage:
  - alternation: 100% (3/3)
  - anchor: 66.7% (2/3)
  - word_boundary: 66.7% (2/3)

**Constraints Chosen:**
- Required: `anchor`
- Forbidden: `word_boundary`
- **Rationale**: Requires anchors but forbids word boundaries, forcing anchor-based solutions. Example solution: `^(djNzGz|PgS|rNA|F5BRkk|hT5P)$`

**Valid Solutions:** 1

---

### Level 4
**Test Data:**
- Includes: `["lPjd19RW", "DhvjU", "iP1bPVD", "hcIJ5h", "YTx"]`
- Excludes: `["HCIJ5H", "DHVJU", "dhvju", "YTX", "IP1BPVD", "LPJD19RW", "ip1bpvd", "lpjd19rw"]`

**Analysis:**
- Found 6 valid solutions
- Feature usage:
  - alternation: 100% (6/6)
  - anchor: 83.3% (5/6)
  - word_boundary: 33.3% (2/6)

**Constraints Chosen:**
- Required: `word_boundary`, `alternation`
- Forbidden: none
- **Rationale**: Requires combining word boundaries with alternation. Example solution: `^\b(lPjd19RW|DhvjU|iP1bPVD|hcIJ5h|YTx)\b$`

**Valid Solutions:** 2

---

### Level 5
**Test Data:**
- Includes: `["ya9P", "T6NCdr5L", "l3h", "O2BXs", "79tzn3"]`
- Excludes: `["yaP", "lh", "TNCdrL", "OBXs", "tzn"]`

**Analysis:**
- Found 5 valid solutions
- Feature usage:
  - alternation: 60% (3/5)
  - anchor: 80% (4/5)
  - character_class: 40% (2/5)
  - word_boundary: 40% (2/5)

**Constraints Chosen:**
- Required: `alternation`
- Forbidden: none
- Meta-constraints:
  - `min_feature_count`: 3
  - `require_features`: `["alternation"]`
- **Rationale**: Requires alternation plus at least 3 total features, creating a complex multi-feature solution. Example solution: `^\b(ya9P|T6NCdr5L|l3h|O2BXs|79tzn3)\b$` (has alternation, word_boundary, anchor = 3 features)

**Valid Solutions:** 1

---

## Summary

All levels now have challenging yet achievable constraints:

1. **Level 1**: Character class required, alternation forbidden (forces creative character class usage)
2. **Level 2**: Anchor + quantifier_range required, word_boundary forbidden (forces quantifier ranges)
3. **Level 3**: Anchor required, word_boundary forbidden (forces anchor-based solutions)
4. **Level 4**: Word boundary + alternation required (forces combination of features)
5. **Level 5**: Alternation required + meta-constraint for 3+ features (forces complex multi-feature solutions)

Difficulty progression: Level 1 < Level 3 < Level 2 < Level 4 < Level 5

