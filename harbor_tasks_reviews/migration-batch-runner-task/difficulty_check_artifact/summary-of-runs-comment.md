## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 3 | 0 | 2 | 0.6 |
| terminus-gpt5-2 | 5 | 1 | 0 | 4 | 0.2 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| TestMilestone1::test_app_py_not_modified | 10 / 10 |
| TestMilestone1::test_negative_position_is_rejected | 10 / 10 |
| TestMilestone1::test_invalid_base_version_is_rejected | 10 / 10 |
| TestMilestone1::test_position_past_document_end_is_rejected | 10 / 10 |
| TestMilestone1::test_empty_text_is_rejected | 10 / 10 |
| TestMilestone1::test_same_position_ordering_is_correct | 10 / 10 |
| TestMilestone1::test_repeated_parallel_same_position_is_stable | 10 / 10 |
| TestMilestone2::test_version_equals_history_length | 10 / 10 |
| TestMilestone2::test_history_version_sequence_is_contiguous | 10 / 10 |
| TestMilestone2::test_replay_content_matches_live | 10 / 10 |
| TestMilestone2::test_replay_version_matches_live | 10 / 10 |
| TestMilestone2::test_reconnect_since_seq_is_exclusive | 10 / 10 |
| TestMilestone2::test_reconnect_returns_ascending_order | 10 / 10 |
| TestMilestone2::test_connect_returns_full_backlog | 10 / 10 |
| TestMilestone2::test_replay_matches_live_after_parallel_same_position_inserts | 6 / 10 |
| TestMilestone2::test_fetch_history_returns_defensive_copy | 10 / 10 |
| TestMilestone2::test_reconnect_returns_defensive_copy | 10 / 10 |
| TestMilestone2::test_connect_returns_defensive_copy | 10 / 10 |
| TestMilestone2::test_history_valid_detects_missing_required_metadata | 10 / 10 |
| TestMilestone1::test_boolean_inputs_are_rejected | 8 / 10 |
| TestMilestone1::test_rejected_edit_leaves_state_and_seq_unchanged | 8 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ❌ FAIL | Two systematic failure patterns emerge across 6 trials: (1) Trials 1, 2, 5, 6 fail on `test_replay_matches_live_after_parallel_same_position_inserts` because `replay()` returns extra keys (`history` or `last_seq`) beyond `{"content": ..., "version": ...}`. The instructions say replay 'should produce the same content and version as the live run' but never specify the exact return schema for `replay()` - agents reasonably include additional fields. (2) Trials 3, 4 fail on boolean rejection tests because agents raise `TypeError` instead of `ValueError`. The instruction says 'Numeric arguments must reject booleans' but never specifies which exception type to raise. The test only catches `ValueError`, so `TypeError` causes test failure. Both failures are systematic across trials and stem from under-specified implementation details: the exact return schema for `replay()` and the required exception type for boolean rejection. |
<!-- test-summary-end -->