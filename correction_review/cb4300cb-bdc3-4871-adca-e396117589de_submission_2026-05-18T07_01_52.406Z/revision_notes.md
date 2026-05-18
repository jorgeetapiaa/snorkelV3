# Review report: outlier-detection-transactions

Status: PASS

Task location: correction_review/cb4300cb-bdc3-4871-adca-e396117589de_submission_2026-05-18T07_01_52.406Z

## Summary

This task asks the agent to implement /app/detect_outliers.py to clean /data/transactions.csv with rolling-window IQR and Z-score outlier detection, date anomaly handling, and structured JSON reporting. Compared with the original package under correction_review/d2fb1b69-2783-40c4-89d1-34cfcbda9c12_submission/outlier-detection-transactions, this revision changes only solution/solve.sh and tests/test_outputs.py. It addresses the prior reviewer’s oracle/verifier alignment gaps (future-timestamp semantics, both-method support, stricter CSV and missing-value checks) while keeping instruction.md, task.toml, environment/Dockerfile, and tests/test.sh unchanged. Oracle run and LLMaJ check both pass locally.

## Blocking issues

none

## Medium / low findings

1. Submission notes mismatch (medium): The submitter’s written summary describes moving pytest into the Dockerfile and removing runtime pip installs from tests/test.sh and solution/solve.sh. The actual diff versus the original package shows no changes to environment/Dockerfile or tests/test.sh, and solution/solve.sh still begins with a runtime pip install of pandas and numpy even though those packages are already installed in the image. This does not block acceptance because the oracle and verifier pass, but future submission notes should list only files that actually changed.

2. Redundant oracle pip install (low): solution/solve.sh still runs pip install --no-cache-dir pandas==2.2.0 numpy==1.26.4 before writing the script. The Dockerfile already installs the same pinned versions. Removing that line would make the oracle fully offline-friendly without changing behavior, but it is not required for TB1 validity when network is available during the oracle phase.

3. Shallow configurability anti-cheat (low): test_rolling_window_configurable and test_both_iqr_and_zscore_supported still rely on source-text heuristics rather than runtime proof that both methods affect outputs. Runtime outlier and formatting tests provide enough practical coverage for this task; this is a pre-existing style choice, not a regression from this revision.

## Validation reviewed

No eval README was present; the platform note that the oracle had failed was treated as the eval signal.

Submitter-reported validation: Docker build pass, oracle pass, 27/27 tests, reward 1, offline pass. The written notes overstate Dockerfile/test.sh changes relative to the original package (see medium finding above).

Reviewer validation:
- Package comparison: instruction.md, task.toml, rubrics.txt, environment/Dockerfile, and tests/test.sh are byte-identical to the original nested package. Only solution/solve.sh and tests/test_outputs.py differ.
- instruction.md was not edited.
- Oracle run via ./scripts_bash/harbor-run-auto-increment.sh --agent oracle --path correction_review/cb4300cb-bdc3-4871-adca-e396117589de_submission_2026-05-18T07_01_52.406Z --job-name oracle-outlier-detection-review: mean reward 1.0, 27/27 verifier tests passed, reward.txt contains 1.
- LLMaJ check via stb harbor check -m @anthropic/claude-opus-4-6 -o output-outlier-detection-transactions-review.json: all eleven quality checks pass.

Prior reviewer requirements addressed in this revision:
- Future timestamps: solve.sh now flags dates after pd.Timestamp.now(); test_future_timestamp_detection asserts at least one future_timestamp entry for a +365 day fixture.
- Both methods: test_both_iqr_and_zscore_supported now requires has_iqr and has_zscore; the oracle uses IQR on amount and Z-score on balance.
- Stricter verifier: test_csv_formatting_preserved compares non-outlier rows byte-for-byte; test_missing_numeric_values requires exit code 0 and a report file.
- Test deps in test.sh: preserved as in the original (pytest installed at verifier runtime with pinned versions).
- Empty solution;C / tests;C folders: not present in the corrected tree.

## Overall recommendation

READY TO ACCEPT. The correction fixes the prior alignment blockers, preserves task intent, leaves instructions untouched, and reproduces cleanly with oracle reward 1 and a full LLMaJ pass. Tighten submission notes on the next cycle so they match the real file diff.

## Summary by category

Alignment

1. Instructions not tested

none

2. Excessive test coverage

none

Verifier

none

Dockerfile

none

Task files and assets

none

task.toml

none

Oracle solution

Redundant runtime pip install in solve.sh
The oracle still pip-installs pandas and numpy at the start of solve.sh although the image already provides them. Harmless when network is available; optional cleanup only.

Validation and submission notes

Submission notes do not match the actual diff
Written notes claim Dockerfile and test.sh were changed for offline pytest placement, but those files are unchanged versus the original package. Oracle and verifier results are otherwise credible and reproduced locally.

Other

none
