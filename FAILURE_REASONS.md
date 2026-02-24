# Battleship-TCP Task Failure Analysis

## Overview

This document analyzes all failed runs for the `battleship-tcp` task, categorizing failure reasons and proposing solutions. The task requires agents to implement a TCP-based Battleship solver that uses probabilistic heatmaps and constraint reasoning to efficiently sink all ships.

**Current Task Difficulty**: HARD (<40% pass rate)

## Failed Runs Summary

### Run 1: `battleship-tcp__n5c5kyr` (2026-01-01 19:13:31)
**Model**: GPT-5 (terminus-2)  
**Status**: Environment Setup Failure  
**Exception**: `RuntimeError` - Docker compose command failed

**Failure Reason**: 
- Network connectivity issue preventing Docker from pulling base image `python:3.13-slim-bookworm`
- Error: `failed to fetch oauth token: Post "https://auth.docker.io/token": dial tcp [2600:1f18:2148:bc00:ac30:4651:d954:aff6]:443: connect: network is unreachable`
- This is an infrastructure/environment issue, not an agent implementation issue

**Potential Solutions**:
- Retry the run when network connectivity is restored
- Use a pre-built Docker image cache to avoid network dependency
- Configure Docker to use a different registry mirror
- This failure is not related to task difficulty and should be excluded from pass rate calculations

---

### Run 2: `battleship-tcp__8kJB3x6` (2026-01-01 19:13:43)
**Model**: GPT-5 (terminus-2)  
**Status**: Verifier Timeout/Cancellation  
**Exception**: `asyncio.exceptions.CancelledError`

**Failure Reason**:
- Verifier execution was cancelled, likely due to timeout
- Agent may have completed execution but verifier timed out during test execution
- Could indicate agent took too long or verifier had resource constraints

**Potential Solutions**:
- Increase verifier timeout limits
- Optimize agent execution time
- Check for resource constraints (CPU/memory) during verifier execution
- Investigate if agent is hanging or taking excessive time

---

### Run 3-6: `battleship-tcp__B2JzTZg`, `f82AQ5G`, `HA3virp`, `QfExXxi` (2026-01-01 19:13:52)
**Model**: GPT-5 (terminus-2)  
**Status**: Test Failures (Reward: 0.0)  
**Agent Execution**: Completed (2 episodes each, ~4-5 minutes execution time)

**Failure Reasons** (based on test patterns):
1. **Belief Grid Constraint Violations**: Agents are shooting at cells that violate near-miss distance constraints
   - Example: Shooting at cell (0, 1) when there's a near-miss at (0, 0) with distance 2, but the shot is only 1 Manhattan distance away
   - Agents are not properly respecting the constraint that after a near-miss response (1-5), they must not shoot at cells closer than the reported distance

2. **Performance Requirements**: Likely failing average shots threshold (≤47 shots per game)
   - Agents may be using inefficient strategies that exceed the 47-shot average
   - May have too many games exceeding the 90-shot hard limit
   - May not meet the 80% instance threshold (80 out of 100 games ≤47 shots)

3. **TCP Communication Issues**: Possible failures in:
   - Proper TCP connection handling
   - Shot sequence replay verification
   - Output file format consistency

**Potential Solutions**:
- Implement proper constraint reasoning that respects Manhattan distance constraints from near-miss responses
- Improve probabilistic heatmap algorithm to better prioritize high-probability cells
- Add explicit checks to prevent shooting at cells that violate near-miss constraints (unless adjacent to a HIT)
- Optimize shot selection algorithm to reduce average shots per game
- Ensure proper belief grid maintenance with codes: -1 (unknown), 0 (wide miss), 1-5 (near miss), 100 (hit)

---

### Run 7: `battleship-tcp__zeSLZLY` (2026-01-01 19:14:04)
**Model**: Claude Sonnet 4.5 (terminus-2)  
**Status**: Test Failures (Reward: 0.0)  
**Agent Execution**: Completed (24 episodes, ~8 minutes execution time)

**Failure Reasons**: Similar to GPT-5 runs:
- Belief grid constraint violations
- Performance threshold failures
- Possible TCP communication or output format issues

**Notable**: Agent used significantly more episodes (24 vs 2 for GPT-5), suggesting it may have been retrying or iterating more, but still failed the same core tests.

---

### Run 8-11: `battleship-tcp__doDsPLc`, `dUFYNkV`, `Ka7LKUV`, `tDHGfXV` (2026-01-01 19:14:47)
**Model**: Claude Sonnet 4.5 (terminus-2)  
**Status**: Test Failures (Reward: 0.0)  
**Agent Execution**: Completed (varying episodes: 3-26, ~4-7 minutes execution time)

**Failure Reasons**: 
- Same pattern as previous Claude Sonnet run
- Belief grid constraint violations (confirmed in test output for `tDHGfXV`)
- Performance requirements not met
- Constraint reasoning not properly implemented

**Specific Example from `tDHGfXV` test output**:
```
Seed 42: Shot 4 at (0, 1) violates belief grid - near-miss at (0, 0) with distance 2, but shot is only 1 away
Seed 42: Shot 5 at (0, 2) violates belief grid - near-miss at (0, 1) with distance 3, but shot is only 1 away
```

---

### Run 12-13: `battleship-tcp__XSViTLJ`, `z7b3eQe` (2026-01-01 19:27:01)
**Model**: GPT-5 (terminus-2)  
**Status**: Test Failures (Reward: 0.0)  
**Agent Execution**: Completed (2 episodes each, ~3-4 minutes execution time)

**Failure Reasons**: Same as earlier GPT-5 runs - belief grid violations and performance failures.

---

### Run 14: `battleship-tcp__EiLaLBh` (2026-01-01 19:27:11)
**Model**: Claude Sonnet 4.5 (terminus-2)  
**Status**: Test Failures (Reward: 0.0)  
**Agent Execution**: Completed (14 episodes, ~4 minutes execution time)

**Failure Reasons**: Same pattern as other Claude Sonnet runs.

---

### Run 15: `battleship-tcp__HAJsr6c` (2026-01-01 19:27:11)
**Model**: Claude Sonnet 4.5 (terminus-2)  
**Status**: Incomplete (No result.json)  
**Agent Execution**: Unknown

**Failure Reason**: Run did not complete or result file was not generated. May have crashed, timed out, or been interrupted.

---

## Common Failure Patterns

### 1. Belief Grid Constraint Violations (Most Common)
**Issue**: Agents are not properly respecting Manhattan distance constraints from near-miss responses.

**Test**: `test_belief_grid_codes_functional` and `test_constraint_reasoning_respects_near_misses`

**Root Cause**: 
- After receiving a near-miss response (1-5), agents must not shoot at cells closer than the reported Manhattan distance
- Exception: Cells adjacent to a HIT are allowed (to finish sinking a ship)
- Agents are violating this constraint by shooting too close to near-miss locations

**Required Fix**:
- Implement proper constraint tracking for near-miss responses
- Before selecting a target, check all near-miss constraints and ensure the target cell is at least the reported distance away
- Only allow violations if the target is adjacent (Manhattan distance = 1) to a known HIT

### 2. Performance Threshold Failures
**Issue**: Agents exceed the average shots threshold (≤47 shots per game) or fail the instance threshold (80% of games ≤47 shots).

**Test**: `test_performance_requirements`

**Root Cause**:
- Inefficient shot selection strategies
- Not properly using probabilistic heatmaps to prioritize high-probability cells
- May be using random or grid-search patterns instead of probability-based targeting

**Required Fix**:
- Implement proper probabilistic heatmap that enumerates all possible ship placements consistent with current knowledge
- Update probabilities based on hits, misses, and near-miss constraints
- Select targets with highest probability scores
- Optimize algorithm to reduce average shots

### 3. TCP Communication and Output Format
**Issue**: Possible failures in TCP communication protocol or output file formatting.

**Tests**: `test_tcp_connection`, `test_output_file_format`, `test_shot_sequence_replay_verification`

**Root Cause**:
- Incorrect TCP message formatting (must send `"ROW COL\n"` with newline)
- Output files (`/app/fleet.txt`, `/app/shots.json`) not created or in wrong format
- Shot sequences don't match actual gameplay (anti-cheating check)

**Required Fix**:
- Ensure proper TCP socket communication with correct message format
- Create output files in required format (10x10 grid for fleet.txt, JSON for shots.json)
- Ensure shot sequences in JSON match actual shots fired during TCP communication

---

## Test Failure Breakdown

Based on test output analysis, the following tests are failing:

1. ✅ **PASSING** (8 tests):
   - `test_static_constraints`
   - `test_agent_no_file_reads`
   - `test_agent_class_exists`
   - `test_play_game_signature`
   - `test_shot_sequence_replay_verification`
   - `test_shot_sequence_format`
   - `test_belief_grid_maintenance` (static check)
   - `test_probabilistic_heatmap_strategy` (static check)

2. ❌ **FAILING** (11 tests):
   - `test_tcp_connection` - TCP communication or game completion issues
   - `test_single_game_completion` - Games not completing successfully
   - `test_output_file_format` - Output file format or game completion
   - `test_performance_requirements` - Average shots >47 or instance threshold <80%
   - `test_multiple_games_sequential` - Sequential game execution failures
   - `test_output_consistency` - Output consistency across games
   - `test_no_duplicate_shots` - Duplicate shot detection
   - `test_tcp_communication_required` - TCP communication verification
   - `test_output_file_contains_only_shot_cells` - Output file content validation
   - `test_constraint_reasoning_respects_near_misses` - **CRITICAL**: Near-miss constraint violations
   - `test_belief_grid_codes_functional` - **CRITICAL**: Belief grid semantic violations

---

## Recommendations for Difficulty Adjustment (Hard → Medium)

To move from **HARD** (<40% pass rate) to **MEDIUM** (40-60% pass rate), consider the following adjustments:

### 1. Relax Performance Thresholds

**Current Requirements**:
- Average shots per game: ≤47 (excluding hard limit failures and worst 10 games)
- Instance threshold: ≥80% of games (80/100) must meet ≤47 shots
- Hard limit: 90 shots per game
- Failure rate: ≤10% of games may exceed hard limit

**Proposed Adjustments for Medium Difficulty**:
- **Average shots per game**: Increase to ≤55 shots (from 47)
  - Rationale: Gives agents more room for suboptimal strategies while still requiring efficiency
  - Impact: More agents will pass the average threshold requirement

- **Instance threshold**: Reduce to ≥70% of games (70/100) must meet average threshold
  - Rationale: Allows more variability in performance across different game seeds
  - Impact: Agents with occasional poor performance on difficult seeds can still pass

- **Hard limit**: Keep at 90 shots (prevents infinite loops)
- **Failure rate**: Keep at ≤10% (prevents too many catastrophic failures)

### 2. Relax Constraint Reasoning Requirements

**Current Requirement**: Agents must strictly respect near-miss constraints (no shooting closer than reported distance, except adjacent to HITs).

**Proposed Adjustment for Medium Difficulty**:
- Allow a small tolerance for constraint violations (e.g., allow 1-2 violations per game)
- Or: Only enforce constraints for near-misses with distance ≥3 (ignore violations for distances 1-2)
- Rationale: Makes the constraint reasoning requirement less strict while still encouraging proper implementation
- Impact: Agents with minor constraint reasoning bugs can still pass

### 3. Reduce Number of Test Games

**Current**: 100 games per evaluation

**Proposed Adjustment for Medium Difficulty**:
- Reduce to 50 games per evaluation
- Rationale: Fewer games means less opportunity for edge cases to cause failures
- Impact: Agents with occasional failures on specific seeds have better chance of passing

### 4. Simplify Belief Grid Requirements

**Current**: Strict functional testing of belief grid semantics with no violations allowed.

**Proposed Adjustment for Medium Difficulty**:
- Allow belief grid violations if they don't significantly impact performance
- Or: Only test belief grid maintenance statically (code patterns) rather than functionally
- Rationale: Focuses on whether agents attempt to maintain belief grid rather than perfect implementation
- Impact: Agents with minor belief grid bugs can pass if they still achieve good performance

### 5. Provide More Guidance in Instructions

**Current**: Instructions describe the requirements but don't provide detailed implementation hints.

**Proposed Addition for Medium Difficulty**:
- Add more explicit examples of constraint reasoning
- Provide pseudocode for probabilistic heatmap approach
- Include examples of how to handle near-miss constraints
- Rationale: Better guidance helps agents implement correct solutions
- Impact: Reduces implementation errors and improves pass rate

### 6. Adjust Test Seed Difficulty

**Current**: Uses random seeds that may include particularly difficult ship placements.

**Proposed Adjustment for Medium Difficulty**:
- Use a curated set of seeds that are representative but not overly difficult
- Or: Exclude the most difficult seeds from evaluation
- Rationale: Ensures agents are tested on reasonable game configurations
- Impact: Reduces failures due to edge case ship placements

---

## Summary of Recommended Changes

**Priority 1 (Highest Impact)**:
1. Increase average shots threshold from 47 to 55
2. Reduce instance threshold from 80% to 70%
3. Allow small tolerance for constraint violations (1-2 per game)

**Priority 2 (Moderate Impact)**:
4. Reduce test games from 100 to 50
5. Relax constraint enforcement (only enforce for distance ≥3)

**Priority 3 (Lower Impact, but helpful)**:
6. Add more implementation guidance in instructions
7. Use curated test seeds

**Expected Outcome**: These changes should move the task from <40% pass rate (HARD) to 40-60% pass rate (MEDIUM) by:
- Allowing agents with suboptimal but functional implementations to pass
- Reducing the strictness of constraint reasoning requirements
- Providing more tolerance for minor implementation bugs
- Focusing evaluation on core functionality rather than perfect optimization

---

## Notes

- Infrastructure failures (network issues, timeouts) should be excluded from pass rate calculations
- The core challenge (probabilistic heatmap + constraint reasoning) should remain, but with more forgiving thresholds
- Static checks (code patterns) are already passing, indicating agents understand the requirements
- Functional tests are the main failure point, suggesting implementation correctness is the issue

