package com.acme.secretrepl.integration;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.acme.secretrepl.SecretReplicaEngine;
import com.acme.secretrepl.model.RegionId;
import com.acme.secretrepl.model.ReplicationResult;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.observe.ReplicationOrderingObserver;
import com.acme.secretrepl.policy.ReplicationPolicy;
import com.acme.secretrepl.policy.ReplicationPolicyLoader;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.policy.TombstonePolicyLoader;
import com.acme.secretrepl.rotate.RotationCoordinator;
import com.acme.secretrepl.store.RegionStore;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

/** Integration coverage for multi-region secret replication revocations. */
final class SecretReplIntegrationTest {

  @AfterEach
  void clearHooks() {
    ReplicationOrderingObserver.clearListeners();
    RotationCoordinator.clearRotationGate();
  }

  @Test
  void replication_policy_reads_primary_file_not_defaults() throws Exception {
    assertTrue(Files.exists(Path.of("/app/config/replication_defaults.json")));
    ReplicationPolicy policy =
        ReplicationPolicyLoader.loadPrimary(Path.of("/app/config/replication_policy.json"));
    assertTrue(policy.tombstoneBeforeRotate());
    assertEquals("lexicographic_rotation_id", policy.rotationTieBreak());
    assertEquals(2, policy.mergeQuorum());
  }

  @Test
  void tombstone_policy_reads_primary_file_not_defaults() throws Exception {
    assertTrue(Files.exists(Path.of("/app/config/tombstone_defaults.json")));
    TombstonePolicy policy =
        TombstonePolicyLoader.loadPrimary(Path.of("/app/config/tombstone_policy.json"));
    assertEquals("authoritative", policy.tombstoneMode());
    assertEquals("transitive", policy.propagationDepth());
    assertEquals(25L, policy.failoverGraceMs());
  }

  @Test
  void revoked_secret_not_resurrected_after_sync() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("db/password");
    engine.writeVersion(new SecretVersion(id, "r1", 1, "cipher-a", 10L));
    engine.local().revoke(id, new Tombstone(100L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.writeVersion(new SecretVersion(id, "r-stale", 2, "cipher-b", 5L));
    engine.sync(List.of(remote));
    assertNull(engine.local().activeCredential(id));
    assertNotNull(engine.local().tombstone(id));
  }

  @Test
  void concurrent_rotations_resolve_lexicographic_rotation_id() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("api/key");
    List<SecretVersion> candidates =
        List.of(
            new SecretVersion(id, "rot-z", 2, "cipher-z", 2L),
            new SecretVersion(id, "rot-a", 1, "cipher-a", 1L));
    SecretVersion winner = engine.rotations().resolveConcurrent(engine.local(), candidates);
    assertEquals("rot-a", winner.rotationId());
    assertEquals(1, winner.version());
  }

  @Test
  void failover_does_not_resurrect_revoked_secret() throws Exception {
    SecretReplicaEngine stale = SecretReplicaEngine.createDefault(new RegionId("ap-south-1"));
    RegionStore primary = SecretReplicaEngine.newRemote(new RegionId("us-east-1"));
    SecretId id = new SecretId("tls/cert");
    stale.revoke(id);
    primary.writeVersion(new SecretVersion(id, "r-new", 1, "fresh", 100L));
    assertFalse(stale.failoverPromote(primary, id));
    assertNull(stale.local().activeCredential(id));
  }

  @Test
  void tombstone_propagation_is_transitive_before_rotation_merge() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId parent = new SecretId("root/token");
    SecretId child = new SecretId("root/token/child");
    SecretId grand = new SecretId("root/token/child/grand");
    engine.linkDependent(parent, child);
    engine.linkDependent(child, grand);
    engine.writeVersion(new SecretVersion(parent, "r0", 1, "p", 1L));
    engine.writeVersion(new SecretVersion(child, "r0", 1, "c", 2L));
    engine.writeVersion(new SecretVersion(grand, "r0", 1, "g", 3L));
    engine.revoke(parent);

    AtomicBoolean tombstonesObservedBeforeMerge = new AtomicBoolean(false);
    ReplicationOrderingObserver.addListener(
        graph -> {
          if (graph.isRevoked(grand) && graph.isRevoked(child)) {
            tombstonesObservedBeforeMerge.set(true);
          }
        });

    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    ReplicationResult result = engine.sync(List.of(remote));
    assertTrue(result.tombstonesBeforeRotations());
    assertTrue(engine.local().graph().isRevoked(child));
    assertTrue(engine.local().graph().isRevoked(grand));
    assertTrue(tombstonesObservedBeforeMerge.get());
  }

  @Test
  void authoritative_tombstone_merge_uses_max_epoch() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("vault/root");
    engine.local().revoke(id, new Tombstone(50L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.revoke(id, new Tombstone(200L, false));
    engine.sync(List.of(remote));
    Tombstone merged = engine.local().tombstone(id);
    assertNotNull(merged);
    assertEquals(200L, merged.epochMs());
  }

  @Test
  void stale_credential_suppressed_when_written_before_tombstone_epoch() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("svc/token");
    engine.writeVersion(new SecretVersion(id, "r-old", 1, "old", 10L));
    engine.local().revoke(id, new Tombstone(50L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.writeVersion(new SecretVersion(id, "r-newer", 2, "new", 15L));
    engine.sync(List.of(remote));
    assertNull(engine.local().activeCredential(id));
  }

  @Test
  void sync_merges_rotations_only_after_tombstone_phase() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("mesh/key");
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.writeVersion(new SecretVersion(id, "rot-b", 2, "b", 20L));
    engine.writeVersion(new SecretVersion(id, "rot-a", 1, "a", 5L));
    ReplicationResult result = engine.sync(List.of(remote));
    assertTrue(result.tombstonesBeforeRotations());
    SecretVersion active = engine.local().activeCredential(id);
    assertNotNull(active);
    assertEquals("rot-a", active.rotationId());
  }

  @Test
  void dependent_link_lookup_uses_registered_paths() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId parent = new SecretId("team/root");
    SecretId child = new SecretId("team/root/member");
    engine.linkDependent(parent, child);
    assertTrue(engine.local().graph().dependentsOf(parent).contains(child));
  }

  @Test
  void transitive_propagation_reaches_four_level_chain() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId s0 = new SecretId("chain/s0");
    SecretId s1 = new SecretId("chain/s0/s1");
    SecretId s2 = new SecretId("chain/s0/s1/s2");
    SecretId s3 = new SecretId("chain/s0/s1/s2/s3");
    engine.linkDependent(s0, s1);
    engine.linkDependent(s1, s2);
    engine.linkDependent(s2, s3);
    engine.writeVersion(new SecretVersion(s0, "r0", 1, "a", 1L));
    engine.writeVersion(new SecretVersion(s1, "r0", 1, "b", 2L));
    engine.writeVersion(new SecretVersion(s2, "r0", 1, "c", 3L));
    engine.writeVersion(new SecretVersion(s3, "r0", 1, "d", 4L));
    engine.revoke(s0);
    engine.sync(List.of(SecretReplicaEngine.newRemote(new RegionId("eu-west-1"))));
    assertTrue(engine.local().graph().isRevoked(s3));
  }

  @Test
  void credential_suppressed_at_exact_tombstone_epoch() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("edge/exact-epoch");
    engine.local().revoke(id, new Tombstone(50L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.revoke(id, new Tombstone(50L, false));
    remote.writeVersion(new SecretVersion(id, "stale", 1, "stale", 50L));
    engine.sync(List.of(remote));
    assertNull(engine.local().activeCredential(id));
  }

  @Test
  void tombstone_merge_applies_when_quorum_sources_report_revocation() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("quorum/secret");
    engine.local().revoke(id, new Tombstone(40L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.revoke(id, new Tombstone(90L, false));
    engine.sync(List.of(remote));
    assertEquals(90L, engine.local().tombstone(id).epochMs());
  }

  @Test
  void dependent_child_revoked_when_parent_revoked_before_sync() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId parent = new SecretId("anchor");
    SecretId child = new SecretId("anchor/dep");
    engine.linkDependent(parent, child);
    engine.writeVersion(new SecretVersion(parent, "r0", 1, "p", 1L));
    engine.writeVersion(new SecretVersion(child, "r0", 1, "c", 2L));
    engine.revoke(parent);
    engine.sync(List.of(SecretReplicaEngine.newRemote(new RegionId("eu-west-1"))));
    assertTrue(engine.local().graph().isRevoked(child));
  }

  @Test
  void tombstone_merge_suppression_completes_before_rotation_merge() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId revokedId = new SecretId("revoked/sync");
    SecretId liveId = new SecretId("live/sync");
    engine.local().revoke(revokedId, new Tombstone(100L, false));

    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.writeVersion(new SecretVersion(revokedId, "stale", 1, "stale-cipher", 5L));
    remote.writeVersion(new SecretVersion(liveId, "rot-z", 2, "z-cipher", 20L));
    engine.writeVersion(new SecretVersion(liveId, "rot-a", 1, "a-cipher", 5L));

    java.util.concurrent.atomic.AtomicBoolean rotationBeforeTombstonePhase =
        new java.util.concurrent.atomic.AtomicBoolean(false);
    java.util.concurrent.atomic.AtomicBoolean staleCredentialAtRotationMerge =
        new java.util.concurrent.atomic.AtomicBoolean(false);

    ReplicationOrderingObserver.addRotationMergeStartListener(
        () -> {
          if (!ReplicationOrderingObserver.isTombstoneMergePhaseComplete()) {
            rotationBeforeTombstonePhase.set(true);
          }
          SecretVersion active = engine.local().activeCredential(revokedId);
          Tombstone tombstone = engine.local().tombstone(revokedId);
          if (active != null
              && tombstone != null
              && active.writtenAtMs() <= tombstone.epochMs()) {
            staleCredentialAtRotationMerge.set(true);
          }
        });

    ReplicationResult result = engine.sync(List.of(remote));

    assertTrue(result.tombstonesBeforeRotations());
    assertFalse(
        rotationBeforeTombstonePhase.get(),
        "rotation merge must not start before tombstone merge/suppression phase completes");
    assertFalse(
        staleCredentialAtRotationMerge.get(),
        "stale credentials at or below merged tombstone epoch must be suppressed before rotation merge");
    assertNull(engine.local().activeCredential(revokedId));
    assertNotNull(engine.local().tombstone(revokedId));
    assertEquals(100L, engine.local().tombstone(revokedId).epochMs());
    SecretVersion liveWinner = engine.local().activeCredential(liveId);
    assertNotNull(liveWinner);
    assertEquals("rot-a", liveWinner.rotationId());
  }
}
