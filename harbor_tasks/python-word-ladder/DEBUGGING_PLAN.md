# Debugging Plan: Isolate RuntimeError Issue

## Problem
Oracle solution is failing with RuntimeError during test execution. Need to test each file individually to find the root cause.

## Testing Order (One file at a time)

### Test 1: Verify solution/solve.sh script structure
**File to modify:** `solution/solve.sh`
**Change:** Remove `set -e` (may be causing premature exit)
**Rationale:** Regex-golf doesn't use `set -e`, and it might be causing the script to exit before proper error handling

### Test 2: Verify pexpect installation method
**File to modify:** `solution/solve.sh`
**Change:** Change pexpect installation to use `pip3` instead of `pip`, or add `--break-system-packages` flag
**Rationale:** Python 3.13 might require different pip flags

### Test 3: Verify environment/Dockerfile
**File to modify:** `environment/Dockerfile`
**Change:** Add explicit `pip3` installation or ensure pip is available
**Rationale:** Ensure pexpect is definitely installed in the container

### Test 4: Verify solution script error handling
**File to modify:** `solution/solve.sh`
**Change:** Add explicit error handling and logging to see where it fails
**Rationale:** RuntimeError might be coming from Python code, need to see exact error

### Test 5: Compare with regex-golf solution structure
**File to modify:** `solution/solve.sh`
**Change:** Match the exact structure of regex-golf solution (create separate Python file instead of heredoc)
**Rationale:** Regex-golf works, so matching its structure might help

## Recommended First Test
Start with **Test 1** - Remove `set -e` since regex-golf doesn't use it and it might be causing premature exits.

