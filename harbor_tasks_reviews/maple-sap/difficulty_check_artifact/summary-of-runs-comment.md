## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 4 | 1 | 0 | 0.8 |
| terminus-gpt5-2 | 5 | 1 | 1 | 3 | 0.2 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| test_m1_js_bundle_ready | 10 / 10 |
| test_m1_static_files_match_hashes | 10 / 10 |
| test_m1_case[case_1] | 10 / 10 |
| test_m1_case[case_2] | 8 / 10 |
| test_m1_case[case_3] | 8 / 10 |
| test_m1_case[case_4] | 8 / 10 |
| test_m1_case[case_5] | 7 / 10 |
| test_m2_static_files_match_hashes | 10 / 10 |
| test_m2_case[case_1] | 6 / 10 |
| test_m2_case[case_2] | 6 / 10 |
| test_m2_case[case_3] | 6 / 10 |
| test_m2_case[case_4] | 7 / 10 |
| test_m2_case[case_5] | 7 / 10 |
| test_m3_static_files_match_hashes | 10 / 10 |
| test_m3_case[case_1] | 6 / 10 |
| test_m3_case[case_2] | 6 / 10 |
| test_m3_case[case_3] | 6 / 10 |
| test_m3_case[case_4] | 6 / 10 |
| test_m3_case[case_5] | 5 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ✅ PASS | The trial data shows highly variable failure patterns across runs - different cases fail in different trials, and trial 5 nearly passed everything (18/19 tests, with only one M3 case failing by a small margin of 332200 vs 340000). This variability indicates the failures are due to agent implementation quality and algorithmic difficulty, not systematic specification gaps. The instructions adequately specify: file names (solver.mjs, solver2.mjs, solver3.mjs), API endpoints (GET /state, POST /act), where to find game mechanics (source code directories), success criteria (score thresholds), and game parameters (turns, grid size, workers, trees). The source code is available for the agent to inspect for detailed mechanics. The task is rated 'hard' and expert time estimate is 240 minutes, which aligns with the difficulty observed. Trial 5 demonstrates the task IS achievable with good implementation, confirming instructions are sufficient. |
<!-- test-summary-end -->