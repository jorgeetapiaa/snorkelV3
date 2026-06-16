package com.acme.secretrepl.integration;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

/** Ensures integration sources stay aligned with instruction-mapped behaviors. */
final class VerifierTraceabilityTest {

  private static final Path SOURCE =
      Path.of(
          "/app/src/test/java/com/acme/secretrepl/integration/SecretReplIntegrationTest.java");

  @Test
  void integration_file_contains_required_test_names() throws Exception {
    String text = Files.readString(SOURCE);
    assertTrue(text.contains("replication_policy_reads_primary_file_not_defaults"));
    assertTrue(text.contains("tombstone_policy_reads_primary_file_not_defaults"));
    assertTrue(text.contains("revoked_secret_not_resurrected_after_sync"));
    assertTrue(text.contains("concurrent_rotations_resolve_lexicographic_rotation_id"));
    assertTrue(text.contains("failover_does_not_resurrect_revoked_secret"));
    assertTrue(text.contains("tombstone_propagation_is_transitive_before_rotation_merge"));
    assertTrue(text.contains("authoritative_tombstone_merge_uses_max_epoch"));
    assertTrue(text.contains("stale_credential_suppressed_when_written_before_tombstone_epoch"));
    assertTrue(text.contains("sync_merges_rotations_only_after_tombstone_phase"));
    assertTrue(text.contains("dependent_child_revoked_when_parent_revoked_before_sync"));
    assertTrue(text.contains("dependent_link_lookup_uses_registered_paths"));
    assertTrue(text.contains("transitive_propagation_reaches_four_level_chain"));
    assertTrue(text.contains("credential_suppressed_at_exact_tombstone_epoch"));
    assertTrue(text.contains("tombstone_merge_applies_when_quorum_sources_report_revocation"));
    assertTrue(text.contains("tombstone_merge_suppression_completes_before_rotation_merge"));
  }
}
