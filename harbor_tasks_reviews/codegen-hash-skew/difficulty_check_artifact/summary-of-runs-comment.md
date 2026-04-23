## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 5 | 0 | 0 | 1.0 |
| terminus-gpt5-2 | 5 | 1 | 0 | 4 | 0.2 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| test_report_file_exists_after_generation | 10 / 10 |
| test_report_top_level_shape | 10 / 10 |
| test_run_scenario_payload_shape | 10 / 10 |
| test_run_scenario_digests_are_lowercase_hex | 10 / 10 |
| test_report_scenario_keys_are_expected | 10 / 10 |
| test_each_scenario_uses_expected_fields | 10 / 10 |
| test_clean_rebuilds_are_deterministic | 10 / 10 |
| test_direct_edit_converges_to_clean_digest | 10 / 10 |
| test_transitive_edit_converges_to_clean_digest | 10 / 10 |
| test_edit_matrix_is_order_invariant | 10 / 10 |
| test_direct_scope_lower_bound | 10 / 10 |
| test_direct_scope_upper_bound | 10 / 10 |
| test_transitive_scope_lower_bound | 10 / 10 |
| test_transitive_scope_upper_bound | 10 / 10 |
| test_matrix_scope_lower_bound | 10 / 10 |
| test_matrix_scope_upper_bound | 10 / 10 |
| test_matrix_matches_baseline | 10 / 10 |
| test_matrix_a_and_b_keys_match_for_equivalent_content | 10 / 10 |
| test_direct_digest_matches_reported_baseline | 10 / 10 |
| test_transitive_digest_matches_reported_baseline | 10 / 10 |
| test_matrix_digest_matches_reported_baseline | 10 / 10 |
| test_package_keys_deterministic_for_repeated_same_report_generation | 10 / 10 |
| test_package_keys_exist_for_every_package | 10 / 10 |
| test_package_key_values_are_non_empty_strings | 10 / 10 |
| test_keys_change_between_direct_and_transitive_edits | 10 / 10 |
| test_package_keys_match_report_for_same_content_run | 7 / 10 |
| test_top_level_digests_are_hex | 10 / 10 |
| test_scenario_digests_are_hex | 10 / 10 |
| test_direct_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_transitive_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_report_direct_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_report_transitive_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_matrix_a_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_matrix_b_rebuild_matches_independent_dependency_closure | 6 / 10 |
| test_report_changes_when_direct_edit_fixture_changes | 7 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ✅ PASS | The failing tests consistently check that the 'rebuilt' set matches an independently computed dependency closure model. The task instructions clearly state that 'invalidation follows import relationships accurately—every downstream schema that must refresh does, without spurious whole-graph rebuilds.' The tests use `expected_rebuild_set_for_edits` computed from the actual schema fixtures in the codebase - no extra specification is needed beyond what the instructions say. The agent must read and understand the existing codebase's dependency graph and fix the incremental rebuild logic. Trial 4 shows progress (29 passed vs 27 in trials 1-3), indicating the agent is making meaningful improvements. The consistent failures on rebuild-set tests reflect genuine implementation difficulty - the agent needs to correctly implement transitive dependency closure tracking in the TypeScript codegen pipeline. This is classified as 'hard' with 45-minute expert estimate, and 900 seconds is challenging but fair given the agent made visible progress. The failures are due to the inherent difficulty of correctly implementing dependency graph traversal, not missing specification details. |
<!-- test-summary-end -->