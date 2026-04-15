## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 4 | 0 | 1 | 0.8 |
| terminus-gpt5-2 | 5 | 0 | 0 | 5 | 0.0 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| test_verifier_exists | 10 / 10 |
| test_deploy_sh_exists_and_executable | 10 / 10 |
| test_receipt_verifier_exists | 10 / 10 |
| test_audit_trail_verifier_exists | 10 / 10 |
| test_verifier_passes_on_valid_attestations | 10 / 10 |
| test_verification_result_schema | 10 / 10 |
| test_verification_result_has_non_empty_reason_on_failure | 10 / 10 |
| test_verifier_fails_when_sbom_signature_invalid | 10 / 10 |
| test_verifier_fails_when_provenance_signature_invalid | 10 / 10 |
| test_verifier_fails_when_wrong_fingerprint | 10 / 10 |
| test_verifier_fails_when_fingerprint_file_missing | 10 / 10 |
| test_verifier_fails_when_fingerprint_file_invalid_format | 10 / 10 |
| test_verifier_fails_when_current_time_outside_window | 10 / 10 |
| test_verifier_fails_when_current_time_missing | 10 / 10 |
| test_verifier_fails_when_current_time_invalid | 10 / 10 |
| test_verifier_fails_when_not_before_after_not_after | 10 / 10 |
| test_verifier_fails_when_component_extra_key | 10 / 10 |
| test_verifier_fails_when_material_extra_key | 10 / 10 |
| test_verifier_fails_when_components_duplicate_path | 10 / 10 |
| test_verifier_fails_when_subject_sha256_wrong | 10 / 10 |
| test_verifier_fails_when_subject_digest_extra_key | 10 / 10 |
| test_verifier_fails_when_component_empty_path | 10 / 10 |
| test_verifier_fails_when_components_not_sorted | 10 / 10 |
| test_verifier_fails_when_materials_not_array | 10 / 10 |
| test_verifier_fails_when_material_entry_missing_fields | 10 / 10 |
| test_verifier_fails_when_path_not_normalized | 10 / 10 |
| test_verifier_fails_when_path_contains_dotdot | 10 / 10 |
| test_verifier_fails_when_path_has_leading_slash | 10 / 10 |
| test_verifier_fails_when_path_has_double_slash_or_dot_segment | 10 / 10 |
| test_verifier_fails_when_sbom_extra_key | 10 / 10 |
| test_verifier_fails_when_provenance_extra_key | 10 / 10 |
| test_verifier_fails_when_sbom_provenance_inconsistent | 10 / 10 |
| test_verifier_fails_when_materials_wrong_order | 10 / 10 |
| test_verifier_fails_when_path_trailing_slash | 10 / 10 |
| test_verifier_fails_when_subject_sha512_wrong | 10 / 10 |
| test_verifier_fails_when_subject_digest_missing_sha256 | 10 / 10 |
| test_deploy_populates_deployed_and_receipt | 10 / 10 |
| test_audit_trail_verifier_passes | 10 / 10 |
| test_audit_trail_verifier_fails_when_invalid | 10 / 10 |
| test_audit_trail_verifier_fails_when_extra_key | 10 / 10 |
| test_audit_trail_verifier_fails_when_receipt_sha256_missing | 10 / 10 |
| test_audit_trail_verifier_fails_when_receipt_sha256_mismatch | 10 / 10 |
| test_audit_trail_verifier_fails_when_chain_broken | 10 / 10 |
| test_audit_trail_verifier_fails_when_deploy_timestamp_missing | 10 / 10 |
| test_audit_trail_verifier_fails_when_deploy_timestamp_mismatch | 10 / 10 |
| test_audit_trail_verifier_fails_when_step_timestamp_missing | 10 / 10 |
| test_audit_trail_verifier_fails_when_step_timestamps_not_non_decreasing | 10 / 10 |
| test_audit_trail_verifier_fails_when_step_timestamp_outside_24h | 10 / 10 |
| test_audit_trail_verifier_fails_when_step_timestamp_in_future | 10 / 10 |
| test_receipt_verifier_fails_when_receipt_has_builder_id_but_provenance_does_not | 9 / 10 |
| test_receipt_verifier_fails_when_builder_id_mismatch | 10 / 10 |
| test_receipt_verifier_passes_on_valid_receipt | 10 / 10 |
| test_receipt_verifier_fails_when_receipt_too_old | 10 / 10 |
| test_receipt_verifier_fails_when_version_not_one | 10 / 10 |
| test_receipt_verifier_fails_when_manifest_sha256_mismatch | 10 / 10 |
| test_receipt_verifier_fails_when_manifest_sha256_missing | 10 / 10 |
| test_receipt_verifier_fails_when_manifest_sha512_mismatch | 10 / 10 |
| test_receipt_verifier_fails_when_build_output_file_count_wrong | 10 / 10 |
| test_receipt_verifier_fails_when_deploy_nonce_missing | 10 / 10 |
| test_receipt_verifier_fails_when_deploy_nonce_all_zeros | 10 / 10 |
| test_receipt_verifier_fails_when_deploy_nonce_invalid | 10 / 10 |
| test_receipt_verifier_fails_when_verification_result_mismatch | 10 / 10 |
| test_receipt_verifier_fails_when_receipt_key_order_wrong | 10 / 10 |
| test_receipt_verifier_fails_when_extra_top_level_key | 10 / 10 |
| test_receipt_verifier_fails_when_path_keys_not_lexicographic | 10 / 10 |
| test_receipt_verifier_fails_when_verification_result_missing_or_invalid | 10 / 10 |
| test_receipt_verifier_fails_when_deploy_timestamp_empty | 10 / 10 |
| test_receipt_verifier_fails_when_sbom_sha256_wrong_length | 10 / 10 |
| test_receipt_verifier_fails_when_sbom_signature_invalid | 5 / 10 |
| test_receipt_verifier_fails_when_provenance_signature_invalid | 5 / 10 |
| test_receipt_verifier_fails_when_path_value_uppercase_hex | 10 / 10 |
| test_receipt_verifier_fails_when_fingerprint_file_missing | 10 / 10 |
| test_receipt_verifier_fails_when_fingerprint_file_invalid_format | 10 / 10 |
| test_deploy_fails_when_verifier_fails | 10 / 10 |
| test_deploy_fails_when_receipt_verifier_fails | 10 / 10 |
| test_deploy_fails_when_audit_trail_verifier_fails | 10 / 10 |
| test_verifier_fails_when_build_output_hash_mismatch | 10 / 10 |
| test_verifier_fails_when_build_output_has_extra_file | 10 / 10 |
| test_receipt_verifier_fails_when_deployed_hash_mismatch | 10 / 10 |
| test_verifier_fails_when_build_output_contains_symlink | 10 / 10 |
| test_receipt_verifier_fails_when_deployed_contains_symlink | 10 / 10 |
| test_verifier_fails_when_sbom_version_not_one | 10 / 10 |
| test_verifier_fails_when_provenance_version_not_one | 10 / 10 |
| test_verifier_fails_when_component_hash_wrong_length | 10 / 10 |
| test_receipt_verifier_fails_when_receipt_paths_extra_key | 10 / 10 |
| test_receipt_verifier_fails_when_path_value_not_64_chars | 10 / 10 |
| test_receipt_verifier_fails_when_receipt_signature_invalid | 9 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ✅ PASS | The failing tests across all 6 trials consistently involve `test_receipt_verifier_fails_when_sbom_signature_invalid` and `test_receipt_verifier_fails_when_provenance_signature_invalid`. The instruction explicitly states: 'receipt_verifier.py must re-verify signatures and fingerprint' — this is a clear, explicit requirement to re-verify both SBOM and provenance signatures. Trial 2 shows an agent that handled SBOM/provenance re-verification but missed the receipt signature verification instead. The instructions are sufficiently clear about requiring receipt_verifier.py to re-verify all signatures (both attestation signatures and the deploy receipt signature). The consistent failures appear to stem from agents implementing partial signature verification (e.g., verifying the receipt signature but not the SBOM/provenance signatures, or vice versa), not from ambiguous or missing instructions. The requirement is stated clearly enough that a careful agent could implement it correctly — the task is simply hard and agents consistently make implementation errors on the full signature chain, not because the spec is unclear. |
<!-- test-summary-end -->