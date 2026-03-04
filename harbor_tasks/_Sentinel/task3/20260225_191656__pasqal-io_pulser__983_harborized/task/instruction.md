# Use Results.aggregate in QutipBackendV2

## Summary

Refactor `QutipBackendV2.run()` to use the `Results.aggregate` framework for combining noisy trajectory results, and implement a `density_matrix_aggregator` function for averaging quantum states into mixed states.

## Symptoms / Current behavior

Currently, when `QutipBackendV2` runs with stochastic noise (multiple trajectories), it manually accumulates density matrices by hand within the `run()` method. It creates intermediate `qutip.Qobj` zero matrices, iterates over noisy runs, manually converts kets to density matrices, sums them weighted by reps, and finally normalizes. The observables are then computed once on the already-aggregated density matrices.

This manual approach:
- Does not leverage the existing `Results.aggregate` infrastructure.
- Computes observables only on the final averaged state rather than per-trajectory, which means `BitStrings` sampling produces `n_samples` bitstrings total instead of `n_trajectories * n_samples`.
- Has no mechanism to handle `EnergyVariance` specially during aggregation (it just silently computes it on the averaged state).

## Expected behavior

After the fix:

1. **A new `density_matrix_aggregator` function** is created in a new module `pulser_simulation/aggregators.py` and exported from `pulser_simulation`. It takes a list of `QutipState` objects and returns a single `QutipState` whose internal state (`_state`) is the normalized average density matrix. Specifically:
   - For each input state: if the state is a ket (not an operator), convert it to a density matrix via `state * state.dag()`.
   - Sum all density matrices and divide by the number of input states.
   - The result must have `_state.norm()` equal to 1.0 (trace-normalized).
   - The returned `QutipState` uses the `eigenstates` from the first input state.
   - It must be importable as `from pulser_simulation import density_matrix_aggregator`.

2. **`QutipBackendV2.run()` is refactored** in the noisy (stochastic) branch to:
   - Create a separate `Results` object for each repetition of each trajectory (i.e., if a trajectory has `reps` repetitions, create `reps` copies of the `Results`). Each `Results` gets observables computed individually.
   - After collecting all per-trajectory `Results`, call `Results.aggregate(results, **custom_aggregators)` where the custom aggregator maps the state result tag to `density_matrix_aggregator`.
   - The state result tag is determined by finding the tag in the results that starts with `StateResult()`'s `_base_tag` (which is `"state"`).
   - A helper function `_get_state_tag(results: Results) -> str | None` is added at module level in `qutip_backend.py` to find the state tag.

3. **Behavioral changes from aggregation**:
   - The number of bitstrings sampled becomes `n_trajectories * n_samples` (since each trajectory samples independently).
   - `EnergyVariance` is not aggregated. Since `StateResult` has `default_aggregation_method = AggregationMethod.SKIP_WARN`, and the custom aggregator overrides only the state tag, `EnergyVariance` (which has `SKIP_WARN` aggregation) will be skipped with a warning. After aggregation, `"energy_variance"` must not be in the result tags.
   - When `EnergyVariance` is among observables with `n_trajectories > 1`, aggregation must emit a `UserWarning` matching `"Skipping aggregation of \`energy_variance\`."`.

4. **The `Results` object is created once** at the top of `run()` (before the if/else branch) rather than inside each branch, since the noiseless branch also needs it.

5. **`density_matrix_aggregator` must be listed in `__all__`** in `pulser_simulation/__init__.py`.

## Requirements

- Create `pulser-simulation/pulser_simulation/aggregators.py` containing:
  - A `density_matrix_aggregator(values: list[QutipState]) -> QutipState` function that averages quantum states into a mixed density matrix state. For each state in the input list, convert kets to density matrices (`state * state.dag()`), sum all density matrices, divide by the count, and return a `QutipState` with the averaged density matrix.

- Update `pulser-simulation/pulser_simulation/__init__.py` to:
  - Import `density_matrix_aggregator` from `pulser_simulation.aggregators`.
  - Add `"density_matrix_aggregator"` to `__all__`.

- Update `pulser-simulation/pulser_simulation/qutip_backend.py` to:
  - Import `density_matrix_aggregator` from `pulser_simulation.aggregators`.
  - Add a module-level helper `_get_state_tag(results: Results) -> str | None` that iterates through `results.get_result_tags()` and returns the first tag that starts with `StateResult()._base_tag`, or `None`.
  - Move the `Results(...)` instantiation to before the `if/else` branch (used by both branches).
  - In the noisy branch: instead of manually accumulating density matrices, create a fresh `Results` for each repetition, compute observables per-trajectory, collect all `Results` into a list, then return `Results.aggregate(results, **custom_aggregators)` where `custom_aggregators` maps the state tag (if present) to `density_matrix_aggregator`.
  - Remove the manual density matrix accumulation and normalization code.
  - Remove the `numpy` and `qutip` imports that are no longer needed (the refactored code does not directly use `np` or `qutip` in this module).

## Constraints

- Do not modify test files; only implementation code.
- The function `density_matrix_aggregator` must be importable as `from pulser_simulation import density_matrix_aggregator`.
- The class `QutipState` must remain importable as `from pulser_simulation import QutipState`.
