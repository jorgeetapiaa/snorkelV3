# Systematic Testing Plan - Isolate RuntimeError

## Test 1: Minimal Hardcoded Solution (CURRENT)
**File:** `solution/solve.sh`
**Change:** Replaced entire Python code with minimal test that just imports pexpect and spawns harness
**Purpose:** Verify if `solve.sh` can execute at all
**Expected Results:**
- ✅ If it PASSES: solve.sh execution works, issue is in Python logic → proceed to Test 2
- ❌ If it FAILS: solve.sh or Dockerfile issue → proceed to Test 3

---

## Test 2: Simplify Python Logic (if Test 1 passes)
**File:** `solution/solve.sh`
**Change:** Add back basic pexpect interaction but hardcode a single puzzle solution
**Purpose:** Test if pexpect interaction works
**Code to add:**
```python
# Hardcode solution for first puzzle only
child.expect('Welcome to the Word Ladder Challenge!')
child.expect('Enter your solution')
# Send hardcoded solution
child.sendline('test word')
child.expect('✓ PASS!')
sys.exit(0)
```

---

## Test 3: Simplify Dockerfile (if Test 1 fails)
**File:** `environment/Dockerfile`
**Change:** Remove pexpect installation, test if it's a Dockerfile issue
**Purpose:** Verify if Dockerfile is causing the problem
**Change:**
```dockerfile
FROM python:3.13-slim-bookworm
WORKDIR /app
COPY data/dictionary.txt /app/data/dictionary.txt
COPY harness.py /app/harness.py
RUN chmod +x /app/harness.py
# REMOVED: pexpect installation
```

---

## Test 4: Modify harness.py (if Tests 1-3 don't reveal issue)
**File:** `environment/harness.py`
**Change:** Add debug output at the start of main()
**Purpose:** Verify if harness is running
**Change:**
```python
def main():
    print("DEBUG: Harness starting", file=sys.stderr)
    sys.stderr.flush()
    # ... rest of code
```

---

## Test 5: Compare task.toml
**File:** `task.toml`
**Change:** Compare with regex-golf task.toml line by line
**Purpose:** Check for configuration differences

---

## Test 6: Check test.sh
**File:** `tests/test.sh`
**Change:** Compare with regex-golf test.sh
**Purpose:** Verify test runner is correct

