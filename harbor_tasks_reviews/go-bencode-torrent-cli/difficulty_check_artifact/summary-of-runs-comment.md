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
| test_binary_is_executable | 9 / 10 |
| test_info_fields_and_values | 9 / 10 |
| test_info_field_order | 9 / 10 |
| test_info_hash_differs_from_canonical_reencode | 9 / 10 |
| test_info_hash_is_lowercase_hex_sha1 | 9 / 10 |
| test_padding_files_excluded_from_files_output | 9 / 10 |
| test_trackers_from_announce_list | 9 / 10 |
| test_pieces_all_ok_on_pristine_data | 8 / 10 |
| test_pieces_are_sha1_of_padded_stream | 8 / 10 |
| test_magnet_format_with_trackers | 9 / 10 |
| test_magnet_percent_encoding_of_unicode_name | 9 / 10 |
| test_magnet_tracker_percent_encoding | 9 / 10 |
| test_tree_root_and_shape | 9 / 10 |
| test_tree_levels_formula | 9 / 10 |
| test_pieces_partial_last_chunk | 8 / 10 |
| test_extract_b_txt_slice | 7 / 10 |
| test_extract_crosses_file_boundary | 9 / 10 |
| test_extract_exact_end | 9 / 10 |
| test_extract_out_of_bounds_fails_without_writing | 9 / 10 |
| test_extract_rejects_bad_arguments | 9 / 10 |
| test_pretty_printed_outputs_with_trailing_newline | 9 / 10 |
| test_error_exit_on_invalid_invocation | 9 / 10 |
| test_pieces_detects_corrupted_real_file | 8 / 10 |
| test_binary_performs_no_network_syscalls | 9 / 10 |
| test_filemap_coverage_and_lengths | 8 / 10 |
| test_filemap_cross_boundary_segments | 8 / 10 |
| test_filemap_field_order | 8 / 10 |
| test_compact_file_size | 9 / 10 |
| test_compact_header_info_hash | 9 / 10 |
| test_compact_header_integers | 9 / 10 |
| test_compact_bitfield_pristine | 9 / 10 |
| test_compact_file_entries | 9 / 10 |
| test_compact_preamble | 9 / 10 |
| test_compact_flags_after_corruption | 9 / 10 |
| test_compact_merkle_trailer | 9 / 10 |
| test_summary_magic_and_crc32 | 9 / 10 |
| test_summary_padding_and_crossings | 9 / 10 |
| test_summary_tier_count_and_chained_hash | 9 / 10 |
| test_trackers_announce_only_fallback | 9 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ✅ PASS | In trials 1 and 4 (the closest to correct), the single consistent failure is test_extract_b_txt_slice. The error is that the agent's implementation refuses to overwrite an existing output file ('output already exists'/'file exists'). The instructions clearly state the command 'writes /app/output/slice_<start>_<length>.bin containing exactly length bytes' - this implies creating or overwriting the output file. The instructions don't say to fail if the file exists, and the fresh_run fixture clears all outputs before the test suite starts, but another test (like test_extract_crosses_file_boundary or similar) or the fresh_run setup may have already created that specific file. The agent choosing to error on an existing file is an agent implementation error, not a specification gap. Trials 2 and 3 show different failure patterns (missing JSON keys, complete compilation/runtime failure), which indicates agent variability rather than systematic specification issues. The task instructions are sufficiently detailed - they specify exact field names, formats, behaviors, and edge cases for all subcommands. The agent in trials 1 and 4 got 38/39 tests correct, showing the instructions were adequate. |
<!-- test-summary-end -->