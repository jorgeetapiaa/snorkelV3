# Review report: mysql-query-optimise

Status: REQUEST CHANGES.

Task location: correction_review/a004ee82-0dad-46fb-817a-8314006d8470_submission_2026-05-14T22_39_08.939Z/mysql-query-optimise

## Summary

This task asks the agent to generate MySQL slow-query data, analyze normalized query patterns, compute index candidates and temporal correlations, and write /app/optimization.json plus /app/recommendations.txt. The correction is narrowly scoped: only solution/solve.py changed, adding the metadata guards that prevent invalid table-column candidates such as orders.email. That fixes the submitted solve.py drift, but the package still has two fixable blockers: the verifier still enforces an unstated impact-score aggregation rule, and tests/test.sh still exits 0 after pytest failures.

## Blocking issues

1. tests/test_outputs.py still enforces an impact-score aggregation behavior that instruction.md does not specify. The instructions give the per-pattern formula frequency * avg_execution_time * max(selectivity, 0.1), but the output schema collapses candidates to one row per table and columns pair without saying what to do when multiple normalized patterns reference the same candidate. test_impact_score_calculation rejects summed impact values through the upper bound cand["impact_score"] <= freq * avg_time * 1.0 using the first table-matching pattern. The supplied agent analysis shows this was the dominant failure in 6 of 7 trials, with agents otherwise producing near-complete outputs. Because instruction.md cannot be edited in this correction workflow, narrow the verifier so it does not require a hidden max-or-single-pattern aggregation policy, or otherwise document the task as unfixable under the no-instruction-edits rule.

2. tests/test.sh does not propagate verifier failure through its exit code. It runs uv run pytest, writes reward 1 or reward 0 based on the immediate pytest status, but then falls off the end of the script; after a failing pytest run the last executed command is echo 0 > /logs/verifier/reward.txt, so the script exits 0. Update the runner to save the pytest status, write the reward file based on that saved status, and exit with the saved status.

## Medium / low findings

none

## Validation reviewed

I compared the original task at correction_review/df885506-218d-42e9-88b8-97290a602f98_submission/mysql-query-optimise against the corrected task before validation. The only file diff is solution/solve.py, where the two table and column metadata guards were added inside generate_index_candidates. instruction.md, task.toml, environment files, solution/solve.sh, tests/test_outputs.py, and tests/test.sh are otherwise unchanged. No README.md or README.MD eval file is present in the corrected task package.

I started the oracle run and LLMaJ check in parallel. The oracle run completed successfully with mean reward 1.000 and no exceptions, with results written under jobs/oracle-mysql-query-optimise-review1/result.json. The LLMaJ check completed and passed the displayed checks in output-mysql-query-optimise-review.json. These validations confirm the oracle happy path, but they do not resolve the remaining verifier alignment issue or the failing-pytest exit-code path.

## Overall recommendation

NEEDS REVISION. The solve.py correction is appropriate and the oracle passes, but the task should not be accepted until the verifier no longer encodes an unstated impact-score aggregation policy and the test runner exits nonzero when pytest fails.

## Summary by category

Alignment

1. Instructions not tested

none

2. Excessive test coverage

Impact-score aggregation policy is enforced without being specified.
instruction.md gives the formula for each normalized query pattern but does not define how a single index candidate should aggregate impact when multiple patterns reference the same table-column pair. The verifier's upper-bound check rejects summed aggregation even though the prompt never rules it out.

Verifier

tests/test.sh exits 0 on pytest failure.
The script writes reward 0 in the failure branch but does not preserve and exit with the pytest status. This can hide verifier failures from the harness even though reward.txt is written correctly.

Dockerfile

none

Task files and assets

none

task.toml

none

Oracle solution

solution/solve.py drift was fixed.
The corrected solve.py now skips candidates whose table is missing from metadata or whose column is not listed for that table. The actual oracle entrypoint, solution/solve.sh, already contained equivalent guards and passed the oracle run.

Validation and submission notes

No README eval output was present.
I confirmed there is no README file in the corrected task package, matching the submitter's note. Oracle run and LLMaJ check passed, but additional validation is still needed after fixing the verifier and runner blockers.

Other

none
