# Review report: rfc-shap-lime-ktau

Status: REQUEST CHANGES.

Task location: `correction_review/1ed09eb2-8e0c-4323-bfe1-8712ef6228b7_submission_2026-05-16T01_12_41.733Z`

## Summary

This task asks the agent to build `/app/explain_stability.py`, train a fixed RandomForest model, generate SHAP and LIME attribution CSVs across ten seeds, and compare flattened Kendall tau stability. The correction fixes the originally reported identical LIME seed outputs and updates the oracle stability formula to match the flattened pairwise computation. However, the corrected oracle still fabricates most LIME test rows by copying the first 30 computed explanations, and the verifier does not catch that or fully check other explicit model/function requirements.

## Blocking issues

1. `solution/solve.sh` still does not compute one LIME attribution row per test sample. The corrected `compute_lime` computes LIME only for the first `n_unique = min(n_samples, len(X_test))` rows, with the default capped at 30, and then fills every remaining test row by copying `lime_vals[i % n_unique]`. The instruction requires each `/app/lime_seed{seed}.csv` to contain a per-sample attribution matrix with one row per test sample, so copied rows for the rest of the test split do not preserve task intent. Update the oracle to compute LIME explanations for every `X_test` row, or document the task as unfixable under the no-instruction-edits rule if full per-sample LIME computation is not feasible.

2. `tests/test_outputs.py` does not reject the incomplete LIME matrix that the corrected oracle produces. `test_lime_consistency` only compares the first five rows, and `test_lime_varies_across_seeds` only checks that not all seed CSVs are identical, so a solution can compute a small prefix and copy it through the rest of the test set while still passing. Add verifier coverage that validates LIME rows beyond the initial prefix are genuinely computed for their corresponding test samples, or otherwise rejects repeated copied attribution blocks that are not per-sample explanations.

3. `tests/test_outputs.py` does not directly verify the required top-level `compute_stability(attribution_dfs, top_k)` API. The tests recompute tau independently from CSVs, but an agent can inline the logic and omit the callable function while still passing. Add an import-based test that confirms `/app/explain_stability.py` exposes a callable `compute_stability` and that it returns flattened pairwise Kendall tau values for simple controlled DataFrames.

4. `tests/test_outputs.py` uses a different train/test split than the one described in `instruction.md` for multiple independent recomputations. `test_explanation_consistency`, `test_lime_consistency`, and `test_model_is_random_forest` all call `train_test_split` without `test_size=0.3`, while the prompt requires `train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)`. `test_model_is_random_forest` also compares a two-element probability vector by correlation rather than exact numeric equality. Align these verifier checks with the stated split and compare `model_signature.json` to the exact `predict_proba` vector within a numeric tolerance.

## Medium / low findings

none

## Validation reviewed

The submitter reported a clean Docker build, oracle solution pass, 18 of 18 tests passing, `reward.txt = 1`, and an anti-cheating cross-check where the new LIME seed-variation test rejects the original degenerate oracle. I reran the supported oracle wrapper for this corrected package; it completed with mean reward 1.000, zero exceptions, and `verifier/reward.txt` contained `1`. I also ran the LLMaJ check with `stb harbor check`; it wrote `output-rfc-shap-lime-ktau-correction-review.json` and reported pass across the displayed quality checks. No eval-output markdown file was present in the package, consistent with the submitter notes.

## Overall recommendation

NEEDS REVISION. The correction improves the original seed propagation and stability-computation bugs, but the task is not ready to accept until the oracle and verifier enforce true per-sample LIME attribution rows and the verifier covers the explicit function and model-signature requirements.

## Summary by category

Alignment

1. Instructions not tested

`compute_stability(attribution_dfs, top_k)`
The instruction requires a callable top-level `compute_stability` function with flattened Kendall tau behavior. The verifier recomputes tau from files but never imports the script or checks that the required callable exists.

`test_explanation_consistency`, `test_lime_consistency`, `test_model_is_random_forest`
The instruction says the task must use the fixed `test_size=0.3` split. These verifier checks recompute references with the default split, and the model signature check uses correlation on a two-value probability vector instead of exact numeric comparison.

`/app/lime_seed{seed}.csv`
The instruction requires one attribution row per test sample. The verifier only checks a small prefix and seed variation, so copied rows later in the CSV are not rejected.

2. Excessive test coverage

none

Verifier

`tests/test_outputs.py`
The verifier does not catch LIME CSVs where most rows are copied from a small computed prefix rather than computed for the corresponding test samples. Add coverage for later test rows or repeated copied blocks.

`tests/test_outputs.py`
The verifier does not import and call `compute_stability`, despite the instruction requiring that API. Add a controlled import-based test for the function.

`tests/test_outputs.py`
The SHAP consistency, LIME consistency, and model verification checks use a different split than the instruction. Use `test_size=0.3` in these reference recomputations, and compare the exact probability vector within tolerance for the model signature.

Dockerfile

none

Task files and assets

none

task.toml

none

Oracle solution

`solution/solve.sh`
The corrected LIME implementation still computes explanations only for the first 30 test samples and copies those rows for the rest of `X_test`. This violates the required per-sample attribution matrix.

Validation and submission notes

none

Other

none
