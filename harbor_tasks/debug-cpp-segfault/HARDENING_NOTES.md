# Task Hardening Summary: debug-cpp-segfault

## Changes Made to Increase Difficulty

### 1. Instruction Simplification (Reduced Guidance)

**Removed Explicit Elements:**
- ❌ Step-by-step numbered structure (Reproduce → Diagnose → Implement → Verify)
- ❌ Explicit output file names (`/app/processor_fixed.cpp`, `/app/diagnosis.txt`, `/app/verification.txt`, `/app/processor_fixed`)
- ❌ Interface documentation: `processor <input_csv_file> <output_csv_file>`
- ❌ Hint about "safer iteration patterns"
- ❌ Specific method names to preserve (`loadFromFile`, `processData`, `saveToFile`)
- ❌ Prescriptive diagnosis format (e.g., "with parentheses", "Line 77", "Lines 97-119")
- ❌ Exact verification format ("filename: PASS")
- ❌ Complete list of corpus files to test
- ❌ Requirement to compile original binary first
- ❌ Specific time constraint (20s → "under 30s" more vague)

**Kept Sufficient Information:**
- ✅ Source location: `/app/processor.cpp`
- ✅ Corpus location: `/app/corpus/`
- ✅ Which files fail: `large_input.csv`, `stress_test.csv`
- ✅ Output format: CSV with # headers, numerical data
- ✅ Constraint: Don't modify original file
- ✅ Must work on all test datasets
- ✅ Must include technical analysis (75+ words)
- ✅ Must demonstrate real transformation (not hardcoded)

**Changed Tone:**
- Before: Tutorial/guide style with explicit steps
- After: Real-world bug report style

### 2. Environmental Complexity (Distractors Added)

**New Files:**
1. `environment/data_types.h` - Type definitions and structures (unused red herring)
2. `environment/Makefile` - Build targets (some potentially misleading)
3. `environment/README.md` - Project documentation with "known issues" section

**Updated:**
- `environment/Dockerfile` - Now copies distractor files into image

### 3. Metadata Changes

- **Difficulty:** medium → **hard**
- Tags remain the same (debugging, cpp, memory-management, etc.)

### 4. Test Suite (No Changes)

Tests still enforce the same requirements, but agents must now:
- Figure out appropriate file names for deliverables
- Deduce verification format without explicit template
- Navigate distractor files

## Expected Difficulty Impact

### Before Hardening (Medium)
- **Estimated AI Accuracy:** 60-80%
- Very explicit instructions with step-by-step guidance
- All deliverable names specified
- Interface and methods documented
- Hints about iteration patterns

### After Hardening (Hard)
- **Target AI Accuracy:** <40% (ideally 20-35%)
- Realistic bug report format
- Agent must determine deliverable naming
- Must deduce compilation approach
- Must navigate distractors (Makefile, README, unused header)
- Requires actual problem-solving vs. following instructions

## Validation

The oracle solution (`solution/solve.sh`) still works because:
- It creates files with the same names tests expect
- It follows a systematic debugging approach
- The fundamental bug (iterator invalidation) remains unchanged
- All test expectations still met

## Key Hardening Strategies Applied

1. **Reduced Instructional Guidance** - Removed cookbook-style directions
2. **Environmental Noise** - Added distractor files (3 new files)
3. **Implicit Requirements** - Tests enforce, but instructions don't spell out
4. **Real-World Framing** - Bug report instead of tutorial format
5. **Tool Ambiguity** - Don't specify how to compile or debug

These changes align with Terminal-Bench 2.0 hardening principles:
- Guidance removal while maintaining sufficiency
- Environmental realism
- Agent must demonstrate problem-solving capability
