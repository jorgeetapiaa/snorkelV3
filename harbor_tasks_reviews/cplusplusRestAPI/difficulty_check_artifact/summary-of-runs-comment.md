## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 1 | 0 | 4 | 0.2 |
| terminus-gpt5-2 | 5 | 0 | 0 | 5 | 0.0 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| test_health_returns_200 | 10 / 10 |
| test_health_response_schema | 10 / 10 |
| test_health_no_auth_required | 10 / 10 |
| test_get_books_no_auth_returns_401 | 10 / 10 |
| test_get_books_no_auth_error_message | 10 / 10 |
| test_get_books_wrong_token_returns_401 | 10 / 10 |
| test_get_books_wrong_token_error_message | 10 / 10 |
| test_get_books_missing_bearer_prefix_returns_401 | 10 / 10 |
| test_post_books_no_auth_returns_401 | 10 / 10 |
| test_post_books_no_auth_error_message | 10 / 10 |
| test_get_books_returns_200 | 10 / 10 |
| test_get_books_returns_list | 10 / 10 |
| test_post_books_returns_201 | 10 / 10 |
| test_post_books_response_has_id | 10 / 10 |
| test_post_books_id_is_integer | 10 / 10 |
| test_post_books_id_starts_from_1 | 10 / 10 |
| test_post_books_id_auto_increments | 10 / 10 |
| test_post_books_response_has_title | 10 / 10 |
| test_post_books_response_has_author | 10 / 10 |
| test_post_books_response_has_year | 10 / 10 |
| test_post_books_response_has_genre | 10 / 10 |
| test_post_books_missing_title_returns_400 | 10 / 10 |
| test_post_books_missing_author_returns_400 | 10 / 10 |
| test_post_books_missing_year_returns_400 | 10 / 10 |
| test_post_books_missing_genre_returns_400 | 10 / 10 |
| test_post_books_missing_fields_error_key | 10 / 10 |
| test_post_books_missing_fields_error_message | 10 / 10 |
| test_created_book_appears_in_list | 10 / 10 |
| test_server_binary_exists | 10 / 10 |
| test_start_script_exists | 10 / 10 |
| test_post_books_year_too_small_returns_400 | 10 / 10 |
| test_post_books_year_too_large_returns_400 | 10 / 10 |
| test_post_books_invalid_year_error_message | 10 / 10 |
| test_get_books_has_x_total_count_header | 10 / 10 |
| test_get_books_x_total_count_is_integer | 10 / 10 |
| test_get_book_by_id_returns_200 | 10 / 10 |
| test_get_book_by_id_schema | 10 / 10 |
| test_get_book_by_id_correct_data | 10 / 10 |
| test_get_book_nonexistent_returns_404 | 10 / 10 |
| test_get_book_404_error_message | 10 / 10 |
| test_get_book_no_auth_returns_401 | 10 / 10 |
| test_get_book_no_auth_error_message | 10 / 10 |
| test_put_book_returns_200 | 10 / 10 |
| test_put_book_updates_fields | 10 / 10 |
| test_put_book_response_has_correct_schema | 10 / 10 |
| test_put_book_id_unchanged | 10 / 10 |
| test_put_book_nonexistent_returns_404 | 10 / 10 |
| test_put_book_nonexistent_error_message | 10 / 10 |
| test_put_book_missing_fields_returns_400 | 10 / 10 |
| test_put_book_missing_fields_error_message | 10 / 10 |
| test_put_book_no_auth_returns_401 | 10 / 10 |
| test_put_book_no_auth_error_message | 10 / 10 |
| test_delete_book_returns_200 | 10 / 10 |
| test_delete_book_response_has_message | 10 / 10 |
| test_delete_book_message_value | 10 / 10 |
| test_delete_book_removes_it | 10 / 10 |
| test_delete_book_nonexistent_returns_404 | 10 / 10 |
| test_delete_book_nonexistent_error_message | 10 / 10 |
| test_delete_book_no_auth_returns_401 | 10 / 10 |
| test_delete_book_no_auth_error_message | 10 / 10 |
| test_deleted_book_not_in_list | 10 / 10 |
| test_genre_filter_returns_only_matching | 10 / 10 |
| test_genre_filter_returns_200 | 10 / 10 |
| test_genre_filter_returns_list | 10 / 10 |
| test_genre_filter_case_sensitive | 10 / 10 |
| test_put_book_year_invalid_returns_400 | 10 / 10 |
| test_patch_book_returns_200 | 10 / 10 |
| test_patch_book_updates_only_provided_fields | 10 / 10 |
| test_patch_book_response_has_correct_schema | 10 / 10 |
| test_patch_book_id_unchanged | 10 / 10 |
| test_patch_book_nonexistent_returns_404 | 10 / 10 |
| test_patch_book_nonexistent_error_message | 10 / 10 |
| test_patch_book_no_auth_returns_401 | 10 / 10 |
| test_patch_book_no_auth_error_message | 10 / 10 |
| test_patch_book_invalid_year_returns_400 | 10 / 10 |
| test_get_books_pagination_limit | 10 / 10 |
| test_get_books_pagination_page_returns_different_books | 10 / 10 |
| test_get_books_x_total_count_reflects_genre_filter | 10 / 10 |
| test_run_tests_binary_exists | 10 / 10 |
| test_run_tests_binary_is_executable | 10 / 10 |
| test_test_source_exists | 10 / 10 |
| test_run_tests_exits_zero | 10 / 10 |
| test_run_tests_prints_summary_line | 10 / 10 |
| test_run_tests_at_least_8_tests_passed | 10 / 10 |
| test_source_tests_empty_store | 10 / 10 |
| test_source_tests_genre_filter | 10 / 10 |
| test_source_tests_delete | 10 / 10 |
| test_source_no_hardcoded_http | 10 / 10 |
| test_source_tests_update | 10 / 10 |
| test_source_tests_nonexistent_id | 10 / 10 |
| test_run_tests_covers_book_creation | 1 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ❌ FAIL | All 9 trials fail on the same single test: `test_run_tests_covers_book_creation`. The test asserts that the run_tests output must contain 'auto_increment' (with underscore) or 'create' (substring). However, the task instructions describe the test case as 'book creation with auto-increment id' (using a hyphen and the word 'creation'). Agents naturally name their tests using the language from the instructions — they output lines like 'PASS: book creation with auto-increment id' — but 'creation' does not contain the substring 'create' (c-r-e-a-t-e), and 'auto-increment' uses a hyphen not underscore. The instructions never specify that the test must be named with 'auto_increment' (underscore) or that it must literally contain the string 'create'. Trial 2's output even shows a fully correct implementation with descriptive test output that logically satisfies the spirit of the requirement, yet still fails because the verifier requires specific substrings not documented in the instructions. This is a systematic failure caused by hardcoded test expectations that are not communicated to the agent. |
<!-- test-summary-end -->