# Failure Analysis: Traveling Salesman Task

## Overview

This document analyzes all failed test runs for the traveling-salesman task, categorizes failure reasons, and provides potential solutions. The task is currently rated as **HARD** with the following performance:
- **claude-code-4-5-sonnet**: 0.0% (0/5 runs)
- **codex-gpt5**: 60.0% (3/5 runs)

## Current Test Requirements

### Quality Thresholds
- **Average Quality Threshold**: ≤ 1.45 (average tour length must be within 145% of optimal)
- **Hard Limit**: ≤ 1.80 (individual instances can be up to 180% of optimal)
- **Minimum Instances Within Average**: 85% (85 out of 100 instances must meet ≤ 1.45 threshold)
- **Maximum Failure Rate**: 10% (up to 10 instances may exceed the 1.80 hard limit)

### Static Constraints
- **Allowed Imports**: `numpy`, `math`, `random`, `collections`, `itertools`, `__future__`
- **Forbidden Imports**: All others, including `typing`
- **File Size Limit**: 25 KB
- **Prohibited Operations**: I/O, dynamic execution, function introspection

---

## Failed Run Analysis

### Claude-Code-4-5-Sonnet Runs (All 5 Failed)

#### Common Failure: Forbidden Import (`typing`)

**Runs Affected**: All 5 runs (1-5)

**Failure Details**:
```
Failed: Forbidden import: typing
```

**Root Cause**: 
The agent attempted to use type hints by importing the `typing` module, which is explicitly forbidden in the allowed imports list. The test uses AST parsing to detect forbidden imports.

**Test Location**: `test_static_constraints()` in `tests/test_outputs.py:107`

**Potential Solutions**:
1. **Remove type hints entirely**: The instruction explicitly states "You do NOT need to include type hints in your implementation"
2. **Use string annotations**: While `typing` is forbidden, Python 3.7+ supports forward references as strings (e.g., `def solve(self, num_cities: "int", ...)`), but this still requires `typing` for complex types
3. **Best approach**: Simply remove all type annotations and imports - they are not required for functionality

**Impact**: This is a **blocking failure** - the agent cannot pass any tests if it imports `typing`.

---

#### Performance Failures: Quality Threshold Violations

**Run 1** (`claude-code-4-5-sonnet_tbench-task_1`):
- **Failure**: Only 62 instances meet average quality threshold (≤ 1.45), but at least 85 are required (85% of 100)
- **Actual Performance**: 62/100 instances (62%) met the ≤ 1.45 threshold
- **Gap**: 23 instances short of the 85-instance requirement

**Run 2** (`claude-code-4-5-sonnet_tbench-task_2`):
- **Failure**: Only 70 instances meet average quality threshold (≤ 1.45), but at least 85 are required (85% of 100)
- **Actual Performance**: 70/100 instances (70%) met the ≤ 1.45 threshold
- **Gap**: 15 instances short of the 85-instance requirement

**Run 3** (`claude-code-4-5-sonnet_tbench-task_3`):
- **Failure**: Average quality ratio 1.458 exceeds threshold 1.45
- **Actual Performance**: Average quality ratio was 1.458 (0.008 above threshold)
- **Gap**: Very close - only 0.55% above threshold

**Run 4** (`claude-code-4-5-sonnet_tbench-task_4`):
- **Failure**: Only 81 instances meet average quality threshold (≤ 1.45), but at least 85 are required (85% of 100)
- **Actual Performance**: 81/100 instances (81%) met the ≤ 1.45 threshold
- **Gap**: 4 instances short of the 85-instance requirement

**Run 5** (`claude-code-4-5-sonnet_tbench-task_5`):
- **Failure**: Average quality ratio 1.549 exceeds threshold 1.45
- **Actual Performance**: Average quality ratio was 1.549 (6.9% above threshold)
- **Gap**: Significant - 6.9% above threshold

**Root Cause Analysis**:
The agent's TSP solving algorithm is not consistently producing high-quality tours. Possible reasons:
1. **Inefficient query strategy**: Not using queries optimally to gather the most informative distances
2. **Suboptimal tour construction**: The heuristic used (likely nearest-neighbor or MST-based) may not be well-tuned
3. **Limited distance information**: With only 22 queries (50% of 45 possible pairs), the agent must make good decisions about which distances to query
4. **No distance estimation**: Not leveraging triangle inequality to estimate unknown distances

**Potential Solutions**:
1. **Improve query selection**: Query distances that form a spanning tree or hub-and-spoke pattern
2. **Better heuristics**: Use 2-opt or other local search improvements within query budget
3. **Distance estimation**: Use triangle inequality to estimate unknown distances
4. **Adaptive strategies**: Adjust query strategy based on discovered distances

---

### Codex-GPT5 Runs (2/5 Failed)

#### Run 2 (`gpt5_tbench-task_2`)

**Failure**: Only 81 instances meet average quality threshold (≤ 1.45), but at least 85 are required (85% of 100)

**Details**:
- **Actual Performance**: 81/100 instances (81%) met the ≤ 1.45 threshold
- **Gap**: 4 instances short of the 85-instance requirement
- **Other Tests**: All other tests passed (static constraints, interface, validity, budget compliance)

**Analysis**: This run was very close to passing. The agent's solution quality was borderline - it met the average quality threshold overall but had too many individual instances exceeding 1.45.

**Potential Solutions**:
- Minor improvements to the tour construction algorithm
- Better handling of edge cases or difficult TSP instances
- Slight refinement of query strategy

---

#### Run 3 (`gpt5_tbench-task_3`)

**Failure**: Only 83 instances meet average quality threshold (≤ 1.45), but at least 85 are required (85% of 100)

**Details**:
- **Actual Performance**: 83/100 instances (83%) met the ≤ 1.45 threshold
- **Gap**: 2 instances short of the 85-instance requirement
- **Other Tests**: All other tests passed

**Analysis**: Extremely close to passing - only 2 instances away from the requirement. This suggests the agent's approach is fundamentally sound but has minor consistency issues.

**Potential Solutions**:
- Very minor algorithmic tweaks
- Better randomization or tie-breaking in edge cases
- Slight increase in query budget utilization

---

## Summary of Failure Categories

### Category 1: Static Constraint Violations
- **Frequency**: 5/10 runs (all claude-code-4-5-sonnet runs)
- **Issue**: Forbidden `typing` import
- **Severity**: **CRITICAL** - Blocks all tests
- **Solution**: Remove type hints and `typing` imports

### Category 2: Performance Quality Threshold Violations
- **Frequency**: 7/10 runs (all claude-code-4-5-sonnet + 2 codex-gpt5)
- **Issue**: Not meeting quality ratio requirements
- **Sub-issues**:
  - Average quality ratio exceeding 1.45 (2 runs)
  - Insufficient instances meeting ≤ 1.45 threshold (5 runs)
- **Severity**: **HIGH** - Core functionality issue
- **Solution**: Improve TSP solving algorithm and query strategy

---

## Recommendations for Adjusting Difficulty: Hard → Medium

To change the task difficulty from **HARD** (< 40% pass rate) to **MEDIUM** (< 60% pass rate), the following threshold adjustments are recommended:

### Current Performance Baseline
- **codex-gpt5**: 60% pass rate (already at medium threshold)
- **claude-code-4-5-sonnet**: 0% pass rate (blocked by import issue, but performance also insufficient)

### Recommended Threshold Adjustments

#### Option 1: Moderate Relaxation (Recommended)
This approach maintains challenge while making the task more achievable:

1. **Average Quality Threshold**: Increase from **1.45** to **1.50**
   - **Rationale**: 
     - Reference solution average: ~1.287
     - Current threshold (1.45) is ~12.7% above reference
     - New threshold (1.50) is ~16.6% above reference
     - This provides more margin for suboptimal solutions while still requiring reasonable quality
   - **Impact**: Would help runs that are close (e.g., run 3 with 1.458 average)

2. **Minimum Instances Within Average**: Reduce from **85%** to **80%**
   - **Rationale**:
     - Current: 85/100 instances must meet ≤ threshold
     - New: 80/100 instances must meet ≤ threshold
     - Still requires strong consistency (80% pass rate)
     - Allows for 20% of instances to be more challenging
   - **Impact**: Would help runs that are 2-4 instances short (runs 2, 3, 4)

3. **Keep Hard Limit at 1.80**: No change
   - **Rationale**: The 1.80 hard limit (180% of optimal) is already generous and allows for difficult instances

4. **Keep Maximum Failure Rate at 10%**: No change
   - **Rationale**: 10 instances exceeding 1.80 is already reasonable

**Expected Impact**:
- **codex-gpt5**: Likely to improve from 60% to ~80-100% pass rate
- **claude-code-4-5-sonnet**: Would still need to fix import issue, but performance would be more achievable

#### Option 2: More Aggressive Relaxation
If Option 1 doesn't achieve medium difficulty consistently:

1. **Average Quality Threshold**: Increase from **1.45** to **1.55**
   - **Rationale**: Provides even more margin (20.4% above reference solution)

2. **Minimum Instances Within Average**: Reduce from **85%** to **75%**
   - **Rationale**: Allows 25% of instances to exceed average threshold

3. **Hard Limit**: Increase from **1.80** to **1.90**
   - **Rationale**: Allows more tolerance for difficult instances

**Expected Impact**: Would likely push pass rate to 80-100% for both agents (potentially making it "Easy" difficulty)

#### Option 3: Minimal Relaxation (Conservative)
If you want to keep the task challenging:

1. **Average Quality Threshold**: Increase from **1.45** to **1.48**
   - **Rationale**: Small increase (2.1% above current) provides minimal margin

2. **Minimum Instances Within Average**: Reduce from **85%** to **82%**
   - **Rationale**: Small reduction (3 instances) provides minimal margin

**Expected Impact**: Might not be sufficient to reach medium difficulty consistently

---

### Additional Considerations

#### Import Constraint Clarification
The `typing` import restriction is causing 100% failure rate for claude-code-4-5-sonnet. Consider:

1. **Option A**: Add `typing` to allowed imports
   - **Pros**: Removes blocking issue, allows type hints
   - **Cons**: Changes task constraints, may not align with original design intent

2. **Option B**: Keep restriction but improve instruction clarity
   - **Pros**: Maintains original constraint design
   - **Cons**: Agents may still attempt to use typing

3. **Option C**: Allow `typing` but only for type hints (no runtime usage)
   - **Pros**: Compromise solution
   - **Cons**: More complex to enforce

**Recommendation**: Keep the restriction but ensure instructions are very clear that type hints are optional and `typing` is forbidden.

#### Query Budget Considerations
Current budget: 22 queries (50% of 45 possible pairs)

- **Increasing budget**: Would make task easier but changes core challenge
- **Decreasing budget**: Would make task harder
- **Recommendation**: Keep budget at 22 queries - it's a core part of the problem design

---

### Recommended Implementation Plan

**Step 1**: Implement **Option 1** (Moderate Relaxation)
- Update `AVG_QUALITY_THRESHOLD` from `1.45` to `1.50` in `tests/test_outputs.py:40`
- Update `MIN_INSTANCES_WITHIN_AVG` from `0.85` to `0.80` in `tests/test_outputs.py:42`
- Update instruction.md to reflect new thresholds

**Step 2**: Re-run tests and evaluate
- If pass rate is 40-60%: Success (Medium difficulty achieved)
- If pass rate is still < 40%: Proceed to Option 2
- If pass rate is > 60%: Consider Option 3 or revert some changes

**Step 3**: Monitor agent performance
- Track which agents pass/fail
- Adjust thresholds iteratively if needed

---

## Conclusion

The primary barriers to medium difficulty are:
1. **Static constraint violations** (typing import) - blocking issue for one agent
2. **Performance thresholds** - too strict for consistent agent performance

By implementing the recommended threshold adjustments (Option 1), the task should achieve medium difficulty while maintaining its core challenge of solving TSP with limited queries.

