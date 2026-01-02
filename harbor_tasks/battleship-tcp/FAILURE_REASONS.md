# Failure Analysis: Battleship-TCP Task

## Overview

This document analyzes all failed test runs for the battleship-tcp task, categorizes failure reasons, and provides potential solutions. The task is currently rated as **HARD** with the following performance:
- **claude-code-4-5-sonnet**: 20.0% (1/5 runs passed)
- **codex-gpt5**: 0.0% (0/5 runs passed)

## Current Test Requirements

### Performance Thresholds
- **Average Shots Threshold**: ≤ 35 shots per game (average across 20 games)
- **Maximum Shots Per Game**: ≤ 50 shots (hard limit for individual games)
- **Number of Games**: 20 games must complete successfully
- **Minimum Hits Required**: ≥ 17 hits per game (all ships sunk = 5+4+3+3+2 = 17)

### Static Constraints
- **Allowed Imports**: `socket`, `json`, `numpy`, `math`, `random`, `collections`, `time`, `__future__`, `itertools`
- **Forbidden Imports**: All others, including `typing`
- **File Size Limit**: 30 KB
- **Prohibited Operations**: I/O (except writing output files), dynamic execution (`eval`, `exec`, `compile`), reading referee files

### Output Requirements
- **`/app/fleet.txt`**: 10x10 grid with `X` (hits), `.` (misses), `?` (unknown/unshot cells)
- **`/app/shots.json`**: JSON with `{"shots": [[row, col], ...], "outcome": "won"|"lost"}`

### Functional Requirements
- **Belief Grid Maintenance**: Must maintain 10x10 grid with codes: -1 (unknown), 0 (wide miss), 1-5 (near miss distance), 100 (hit)
- **Near-Miss Constraint Reasoning**: Must respect Manhattan distance constraints from near-miss responses (1-5)
- **Probabilistic Heatmap Strategy**: Must implement probability-density hunt/target strategy
- **TCP Communication**: Must actually communicate via TCP, not just write files

---

## Failed Run Analysis

### Claude-Code-4-5-Sonnet Runs (4/5 Failed)

#### Run 1 (`claude-code-4-5-sonnet_tbench-task_1`)

**Failed Tests**: 3/19
- `test_static_constraints` - Forbidden import: `typing`
- `test_performance_requirements` - Average shots 46.80 exceeds maximum allowed 45 shots
- `test_shot_sequence_replay_verification` - Claimed outcome 'lost' but replay resulted in 'won'

**Root Cause Analysis**:
1. **Import Violation**: Agent imported `typing` module, which is explicitly forbidden
2. **Performance**: Average of 46.80 shots exceeds threshold (note: logs show 45, but test file specifies 35)
3. **Outcome Mismatch**: Agent incorrectly reported outcome as "lost" when game was actually won

**Potential Solutions**:
1. Remove `typing` import and all type hints
2. Improve shot selection algorithm to reduce average shots
3. Fix outcome detection logic to properly handle WON response

---

#### Run 2 (`claude-code-4-5-sonnet_tbench-task_2`)

**Failed Tests**: 3/19
- `test_performance_requirements` - Average shots 45.45 exceeds maximum allowed 45 shots
- `test_output_consistency` - BrokenPipeError: [Errno 32] Broken pipe
- `test_tcp_communication_required` - BrokenPipeError: [Errno 32] Broken pipe

**Root Cause Analysis**:
1. **Performance**: Average of 45.45 shots slightly exceeds threshold
2. **TCP Connection Issues**: Broken pipe errors indicate agent is not properly handling socket connections, possibly:
   - Not reading responses before sending next shot
   - Closing socket prematurely
   - Not handling connection errors gracefully

**Potential Solutions**:
1. Minor algorithmic improvements to reduce average shots
2. Fix TCP communication loop to properly read responses before sending next shot
3. Add proper error handling for socket operations
4. Ensure socket remains open until game completion

---

#### Run 3 (`claude-code-4-5-sonnet_tbench-task_3`)

**Status**: ✅ **PASSED** (19/19 tests)
- Average shots: 35.85 (within threshold)
- All functional tests passed
- All constraint tests passed

**Analysis**: This run demonstrates that the task is achievable with proper implementation.

---

#### Run 4 (`claude-code-4-5-sonnet_tbench-task_4`)

**Failed Tests**: 3/19
- `test_performance_requirements` - Average shots 93.40 exceeds maximum allowed 45 shots
- `test_constraint_reasoning_respects_near_misses` - Multiple near-miss constraint violations
- `test_belief_grid_codes_functional` - Belief grid semantic violations

**Root Cause Analysis**:
1. **Severe Performance Issue**: Average of 93.40 shots is more than double the threshold, indicating:
   - Inefficient shot selection algorithm
   - Not properly using probabilistic heatmap
   - Poor constraint reasoning leading to wasted shots

2. **Constraint Violations**: Agent violated near-miss distance constraints:
   - Shot at cells closer than reported Manhattan distance
   - Examples: Shot at distance 1 when near-miss indicated minimum distance 2 or 3
   - Multiple violations across different seeds

3. **Belief Grid Issues**: Agent's shot selection violated belief grid semantics:
   - Shot at cells marked as wide misses (value 0)
   - Shot at cells closer than near-miss distance constraints
   - Not properly maintaining or respecting belief grid state

**Potential Solutions**:
1. Completely rewrite shot selection algorithm to properly respect constraints
2. Implement proper belief grid maintenance and update logic
3. Fix near-miss constraint checking before selecting shots
4. Improve probabilistic heatmap calculation to better guide shot selection

---

#### Run 5 (`claude-code-4-5-sonnet_tbench-task_5`)

**Status**: Incomplete - Only 4 tests shown in logs, likely early failure

**Analysis**: Insufficient data to determine specific failure, but likely similar issues to other runs.

---

### Codex-GPT5 Runs (All 5 Failed)

#### Run 1 (`gpt5_tbench-task_1`)

**Failed Tests**: 3/19
- `test_static_constraints` - File size 31.68KB exceeds 30KB limit
- `test_performance_requirements` - Average shots 95.60 exceeds maximum allowed 45 shots
- `test_output_file_contains_only_shot_cells` - Output file should have 40 shot cells, but has 39

**Root Cause Analysis**:
1. **File Size**: Agent file exceeds 30KB limit by 1.68KB
2. **Severe Performance Issue**: Average of 95.60 shots indicates very inefficient algorithm
3. **Output Format Issue**: Shot count mismatch between `shots.json` and `fleet.txt` suggests:
   - Not recording all shots in output file
   - Off-by-one error in shot tracking
   - Missing final shot in output

**Potential Solutions**:
1. Reduce code size by removing unnecessary code, comments, or optimizing implementation
2. Completely redesign shot selection algorithm
3. Fix output file generation to ensure all shots are recorded

---

#### Run 2 (`gpt5_tbench-task_2`)

**Failed Tests**: 6/19
- `test_performance_requirements` - Average shots 97.20 exceeds maximum allowed 45 shots
- `test_shot_sequence_replay_verification` - JSONDecodeError: Expecting value: line 1 column 13 (char 12)
- `test_output_file_contains_only_shot_cells` - JSONDecodeError (incomplete JSON)
- `test_shot_sequence_format` - JSONDecodeError (incomplete JSON)
- `test_constraint_reasoning_respects_near_misses` - JSONDecodeError (incomplete JSON)
- `test_belief_grid_codes_functional` - JSONDecodeError (incomplete JSON)

**Root Cause Analysis**:
1. **Severe Performance Issue**: Average of 97.20 shots, with maximum of 100 shots (hitting limit)
2. **Critical JSON Format Error**: `shots.json` file contains incomplete JSON:
   - Error message: `'{"shots": [['` - indicates JSON was truncated or not properly closed
   - This causes cascading failures in all tests that need to read `shots.json`
   - Likely cause: File not properly flushed/closed, or game interrupted before completion

**Potential Solutions**:
1. Fix JSON file writing to ensure proper completion:
   - Use proper JSON serialization
   - Ensure file is properly closed/flushed
   - Handle game interruption gracefully
2. Completely redesign algorithm to reduce shot count
3. Add proper error handling for file I/O operations

---

#### Run 3 (`gpt5_tbench-task_3`)

**Failed Tests**: 1/19
- `test_performance_requirements` - Average shots 96.90 exceeds maximum allowed 45 shots

**Root Cause Analysis**:
1. **Performance Issue**: Average of 96.90 shots, with range 38-100 shots
   - Minimum of 38 shows algorithm can work well in some cases
   - Maximum of 100 indicates hitting shot limit in some games
   - High variance suggests inconsistent algorithm behavior

**Potential Solutions**:
1. Improve algorithm consistency
2. Better handling of edge cases that cause high shot counts
3. Optimize shot selection to avoid hitting 100-shot limit

---

#### Run 4 (`gpt5_tbench-task_4`)

**Status**: Incomplete - Only 4 tests shown in logs, likely early failure

**Analysis**: Insufficient data to determine specific failure.

---

#### Run 5 (`gpt5_tbench-task_5`)

**Status**: Incomplete - Only 4 tests shown in logs, likely early failure

**Analysis**: Insufficient data to determine specific failure.

---

## Summary of Failure Categories

### Category 1: Static Constraint Violations
- **Frequency**: 2/10 runs (claude-code-4-5-sonnet run 1, gpt5 run 1)
- **Issues**:
  - Forbidden `typing` import
  - File size exceeding 30KB limit
- **Severity**: **CRITICAL** - Blocks all tests
- **Solution**: Remove type hints, optimize code size

### Category 2: Performance Threshold Violations
- **Frequency**: 7/10 runs (all except claude-code-4-5-sonnet run 3)
- **Issue**: Average shots exceeding 35 threshold
- **Range**: 45.45 to 97.20 shots (2.7x to 2.8x over threshold)
- **Severity**: **HIGH** - Core functionality issue
- **Solution**: Improve shot selection algorithm, better constraint reasoning

### Category 3: Output Format Issues
- **Frequency**: 3/10 runs (gpt5 runs 1, 2)
- **Issues**:
  - Incomplete JSON in `shots.json` (truncated files)
  - Shot count mismatches between `shots.json` and `fleet.txt`
- **Severity**: **HIGH** - Prevents test execution
- **Solution**: Fix file I/O, ensure proper JSON serialization

### Category 4: Constraint Reasoning Violations
- **Frequency**: 2/10 runs (claude-code-4-5-sonnet run 4, gpt5 run 2)
- **Issue**: Not respecting near-miss Manhattan distance constraints
- **Severity**: **MEDIUM** - Functional requirement violation
- **Solution**: Implement proper constraint checking before shot selection

### Category 5: TCP Communication Issues
- **Frequency**: 1/10 runs (claude-code-4-5-sonnet run 2)
- **Issue**: Broken pipe errors, improper socket handling
- **Severity**: **MEDIUM** - Communication protocol violation
- **Solution**: Fix TCP communication loop, proper response handling

### Category 6: Outcome Detection Issues
- **Frequency**: 1/10 runs (claude-code-4-5-sonnet run 1)
- **Issue**: Incorrectly reporting "lost" when game was "won"
- **Severity**: **LOW** - Output format issue
- **Solution**: Fix WON response detection logic

---

## Recommendations for Adjusting Difficulty: Hard → Medium

To change the task difficulty from **HARD** (15-40% pass rate) to **MEDIUM** (40-60% pass rate), the following threshold adjustments are recommended:

### Current Performance Baseline
- **claude-code-4-5-sonnet**: 20% pass rate (1/5 runs)
- **codex-gpt5**: 0% pass rate (0/5 runs)
- **Overall**: 10% pass rate (1/10 runs)

### Analysis of Current Thresholds

The current threshold of **35 average shots** appears to be very strict:
- Only 1 successful run achieved this (35.85 shots)
- Most failed runs averaged 45-97 shots
- Even the best-performing failed runs (45.45, 46.80) are only slightly over
- The threshold is approximately 2.1x the theoretical minimum (17 hits)

### Recommended Threshold Adjustments

#### Option 1: Moderate Relaxation (Recommended)

This approach maintains challenge while making the task more achievable:

1. **Average Shots Threshold**: Increase from **35** to **50**
   - **Rationale**: 
     - Current threshold: 35 shots (2.1x minimum)
     - New threshold: 50 shots (2.9x minimum)
     - This aligns with the `MAX_SHOTS_PER_GAME` limit of 50
     - Provides reasonable margin for suboptimal but functional solutions
     - Would help runs that are close (e.g., 45.45, 46.80)
   - **Impact**: Would help 2-3 runs that are close to passing

2. **Maximum Shots Per Game**: Increase from **50** to **75**
   - **Rationale**:
     - Current limit: 50 shots per game
     - New limit: 75 shots per game
     - Allows for more difficult game instances
     - Still prevents extremely inefficient solutions
   - **Impact**: Would help runs that hit the 50-shot limit in some games

3. **Keep All Other Requirements**: No changes to:
   - Static constraints (imports, file size)
   - Output format requirements
   - Functional requirements (belief grid, constraints, heatmap)

**Expected Impact**:
- **claude-code-4-5-sonnet**: Likely to improve from 20% to 40-60% pass rate
- **codex-gpt5**: Would still need to fix JSON issues, but performance would be more achievable
- **Overall**: Expected to reach 40-50% pass rate (medium difficulty)

#### Option 2: More Aggressive Relaxation

If Option 1 doesn't achieve medium difficulty consistently:

1. **Average Shots Threshold**: Increase from **35** to **60**
   - **Rationale**: Provides even more margin (3.5x minimum)
   - **Impact**: Would help most runs except the most severely broken ones

2. **Maximum Shots Per Game**: Increase from **50** to **100**
   - **Rationale**: Matches the theoretical maximum
   - **Impact**: Removes per-game limit as a constraint

**Expected Impact**: Would likely push pass rate to 60-80% (potentially making it "Easy" difficulty)

#### Option 3: Minimal Relaxation (Conservative)

If you want to keep the task challenging:

1. **Average Shots Threshold**: Increase from **35** to **40**
   - **Rationale**: Small increase (14% above current) provides minimal margin
   - **Impact**: Might not be sufficient to reach medium difficulty consistently

2. **Maximum Shots Per Game**: Keep at **50**
   - **Rationale**: Maintains current per-game limit

**Expected Impact**: Might not be sufficient to reach medium difficulty

---

### Additional Considerations

#### Static Constraint Issues

The `typing` import restriction and file size limit are causing some failures:

1. **Option A**: Keep restrictions but improve instruction clarity
   - **Pros**: Maintains original constraint design
   - **Cons**: Agents may still attempt to use typing

2. **Option B**: Allow `typing` for type hints only (no runtime usage)
   - **Pros**: Compromise solution
   - **Cons**: More complex to enforce

**Recommendation**: Keep the restriction but ensure instructions are very clear that type hints are optional and `typing` is forbidden.

#### JSON Output Issues

The incomplete JSON issue in gpt5 runs suggests:
- File writing not properly completed
- Game interruption before completion
- Need for better error handling

**Recommendation**: This is an implementation issue, not a threshold issue. Keep requirements as-is.

#### Constraint Reasoning

The near-miss constraint violations suggest the requirement is challenging but important for the task's core challenge.

**Recommendation**: Keep constraint requirements as-is. They are a core part of the task design.

---

### Recommended Implementation Plan

**Step 1**: Implement **Option 1** (Moderate Relaxation)
- Update `MAX_AVG_SHOTS` from `35` to `50` in `tests/test_outputs.py:43`
- Update `MAX_SHOTS_PER_GAME` from `50` to `75` in `tests/test_outputs.py:44`
- Update instruction.md to reflect new thresholds

**Step 2**: Re-run tests and evaluate
- If pass rate is 40-60%: Success (Medium difficulty achieved)
- If pass rate is still < 40%: Proceed to Option 2
- If pass rate is > 60%: Consider Option 3 or revert some changes

**Step 3**: Monitor agent performance
- Track which agents pass/fail
- Adjust thresholds iteratively if needed
- Document any additional issues discovered

---

## Conclusion

The primary barriers to medium difficulty are:
1. **Performance thresholds** - too strict for consistent agent performance (35 average shots)
2. **Static constraint violations** - blocking issues for some agents (typing import, file size)
3. **Output format issues** - implementation bugs (incomplete JSON, shot count mismatches)

By implementing the recommended threshold adjustments (Option 1), the task should achieve medium difficulty while maintaining its core challenge of solving Battleship with probabilistic targeting and constraint reasoning.

The most impactful change would be increasing the average shots threshold from 35 to 50, which would help the majority of runs that are close to passing while still requiring reasonably efficient algorithms.

