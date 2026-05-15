# Submission Form Response

## Analysis

Fixable: the task had issues, but I was able to correct them while preserving the original task intent and without editing instruction.md.

## Reason the Task Was Flagged

No README.md or eval output file was present in the downloaded task package. During inspection and local validation, I found that the task passed its original oracle run but had weak generated data, incomplete verifier coverage for required penalty behavior, a non-template test runner, and reproducibility issues in the Dockerfile.

## Issues Found

Issue 1:
- Area: environment, environment/generate_linguistic_data.sh
Issue Category: Weak Anti-Cheating Coverage
- Problem: The generator intended to randomize numeric fields with Bash RANDOM inside awk expressions, but awk received an undefined RANDOM variable, so complexity, attention, precision, and transfer values were effectively constant.
- Evidence: Static inspection showed expressions such as RANDOM/32767 inside awk strings without passing Bash's $RANDOM value. The initial oracle passed because the constant data did not exercise the required global and consistency penalty paths.
- Status: Fixed

Issue 2:
- Area: environment, environment/generate_linguistic_data.sh
Issue Category: Other
- Problem: The environment script contained a terminal-bench canary marker.
- Evidence: A repository scan found terminal-bench-canary in environment/generate_linguistic_data.sh.
- Status: Fixed

Issue 3:
- Area: Docker, environment/Dockerfile
Issue Category: Other
- Problem: The Dockerfile used a floating python:3.13-slim-bookworm base image and installed unpinned apt packages. It also only copied the generator script instead of creating the pre-generated input data described by the instructions.
- Evidence: environment/Dockerfile originally had FROM python:3.13-slim-bookworm and apt-get install -y bc jq. The only language files were created by the oracle at runtime.
- Status: Fixed

Issue 4:
- Area: oracle solution, solution/solve.sh
Issue Category: Incorrect Reference Solution
- Problem: The oracle generated new data at solve time instead of processing the pre-generated corpus, depended on jq/awk from the Docker image, and did not keep final scores clamped after later penalties could push them below the required [0.1, 3.0] range.
- Evidence: solution/solve.sh originally invoked /app/generate_linguistic_data.sh before processing, used jq/awk throughout, and multiplied FMS by global and writing-system penalties after the initial boundary clamp.
- Status: Fixed

Issue 5:
- Area: tests, tests/test_outputs.py
Issue Category: Test Design / Under-Specified Unit Tests
- Problem: The verifier checked output structure and some formulas, but it did not fully validate exact global penalty application, exact writing-system consistency violations, exact triangular violation counts, exact summary statistics, or complete ranking against the derived source data.
- Evidence: The original tests allowed flexibility for transfer symmetry and consistency checks, and test_morphological_calculations expected unpenalized FMS values, which would reject a correct output once penalties were actually exercised.
- Status: Fixed

Issue 6:
- Area: test runner, tests/test.sh
Issue Category: Test Runner / Harness Issue
- Problem: The test runner used an older uv installer, created a project with uv init and uv add, and did not follow the repository template runner with uvx and pytest-json-ctrf.
- Evidence: tests/test.sh originally installed uv 0.7.13 and ran uv init, uv add pytest==8.4.1, and uv run pytest without writing /logs/verifier/ctrf.json.
- Status: Fixed

Issue 7:
- Area: rubric, rubrics.txt
Issue Category: Other
- Problem: The rubric lacked the standard # Rubric 1 header and still described the agent running the data generator, which no longer matched the corrected pre-generated-data setup.
- Evidence: rubrics.txt originally started directly with a criterion about running the data generation script.
- Status: Fixed

## Applicable Issue Categories

- Test Design / Under-Specified Unit Tests
- Incorrect Reference Solution
- Weak Anti-Cheating Coverage
- Test Runner / Harness Issue
- Other

## Files Changed

computational-linguistics/environment/Dockerfile
- Change made: Pinned the Python base image by SHA256 digest, removed unpinned apt package installation, and generated the linguistic input files during image build.
- Reason: The environment should be reproducible, avoid unpinned application packages, and provide the pre-generated lang_*.json files described by the instructions.
- Verification: The official oracle run passed with reward 1.0, and LLMaj passed Pinned Dependencies, Tests Or Solution In Image, Test Deps In Image, and Anti Cheating Measures.

computational-linguistics/environment/generate_linguistic_data.sh
- Change made: Removed the canary marker and replaced the broken awk-based numeric generation with a Python stdlib generator that creates 5 to 12 unique lang_*.json files, includes randomized values, and guarantees the penalty paths are exercised.
- Reason: The previous generator produced mostly constant numeric data and contained a forbidden canary marker.
- Verification: A scan found no remaining canary markers, the official oracle run passed with reward 1.0, and LLMaj passed Anti Cheating Measures.

computational-linguistics/solution/solve.sh
- Change made: Reworked the oracle to process existing /app/lang_*.json files with Python stdlib, compute all metrics and constraints from those inputs, apply penalties while preserving final score boundaries, and write both required outputs.
- Reason: The oracle should solve the task as written against pre-generated data without depending on unpinned jq/awk packages or regenerating the corpus at solve time.
- Verification: The official oracle run passed with reward 1.0, and LLMaj passed Hardcoded Solution.

computational-linguistics/tests/test.sh
- Change made: Aligned the runner with the template format using uv 0.9.5, uvx, pytest==8.4.1, pytest-json-ctrf==0.3.5, and CTRF output.
- Reason: The verifier runner should use the standard pinned dependency and reward-file pattern.
- Verification: The official oracle run passed with reward 1.0.

computational-linguistics/tests/test_outputs.py
- Change made: Replaced the shallow and partially flexible verifier with focused tests for dataset shape, exact formula outputs, penalty counts and application, summary statistics, deterministic ordering, ranking tie-breaks, decimal formatting, and report content.
- Reason: The tests needed to validate the required behavior from instruction.md and reject outputs that skipped the constraint and penalty logic.
- Verification: The official oracle run passed with reward 1.0, LLMaj passed Behavior In Task Description, Behavior In Tests, Informative Test Structure, and Anti Cheating Measures, and ReadLints reported no linter errors.

computational-linguistics/rubrics.txt
- Change made: Added the # Rubric 1 header and updated the first criterion to match the corrected pre-generated data workflow.
- Reason: The rubric should not tell agents to run the data generator after the environment now provides generated inputs at build time.
- Verification: LLMaj passed all checks.

## Validation Performed

- Docker build: pass
- Oracle solution: pass
- Tests: pass
- Reward file created: yes

Notes:
- The initial official oracle wrapper run on the original package passed with reward 1.0, which confirmed that the reported issue was not a simple oracle failure.
- The corrected official Harbor oracle wrapper completed successfully with reward 1.0 and 0 exceptions.
- LLMaj passed all quality checks and wrote output-computational-linguistics-correction.json.
- ReadLints reported no linter errors for tests/test_outputs.py.

## Comments for Reviewer

I did not edit instruction.md. The package did not include README.md eval output, so I used static inspection, an initial oracle run, the corrected oracle run, and the Harbor quality check to identify and verify the fixes.
