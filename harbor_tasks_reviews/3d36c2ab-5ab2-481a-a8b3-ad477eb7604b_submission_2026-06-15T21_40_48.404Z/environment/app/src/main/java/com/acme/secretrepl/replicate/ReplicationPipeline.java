package com.acme.secretrepl.replicate;

import com.acme.secretrepl.config.SecretReplConfig;
import com.acme.secretrepl.constants.ReplConstants;
import com.acme.secretrepl.merge.TombstoneMerger;
import com.acme.secretrepl.merge.VersionMerger;
import com.acme.secretrepl.model.ReplicationResult;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.observe.ReplicationOrderingObserver;
import com.acme.secretrepl.store.RegionStore;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Multi-region replication sync pipeline. */
public final class ReplicationPipeline {
  private final SecretReplConfig config;
  private final TombstonePropagator propagator;
  private final TombstoneMerger tombstoneMerger;
  private final VersionMerger versionMerger;
  private int passNumber;

  public ReplicationPipeline(
      SecretReplConfig config,
      TombstonePropagator propagator,
      TombstoneMerger tombstoneMerger,
      VersionMerger versionMerger) {
    this.config = config;
    this.propagator = propagator;
    this.tombstoneMerger = tombstoneMerger;
    this.versionMerger = versionMerger;
  }

  public ReplicationResult sync(RegionStore local, List<RegionStore> remotes) {
    passNumber++;
    List<SecretId> suppressed = new ArrayList<>();
    List<SecretId> merged = new ArrayList<>();
    boolean tombstonesFirst =
        config.replicationPolicy().tombstoneBeforeRotate()
            && !ReplConstants.ROTATE_BEFORE_TOMBSTONE_PROPAGATION;

    Set<SecretId> allIds = new HashSet<>(local.graph().allSecretIds());
    for (RegionStore remote : remotes) {
      allIds.addAll(remote.graph().allSecretIds());
    }

    if (!tombstonesFirst) {
      mergeRotations(local, remotes, allIds, merged);
    }

    propagator.propagateAll(local.graph());

    for (SecretId id : allIds) {
      List<Tombstone> ts =
          collectTombstones(local, remotes, id);
      if (ts.isEmpty()) {
        continue;
      }
      if (ts.size() < config.replicationPolicy().mergeQuorum()) {
        continue;
      }
      Tombstone mergedTs = tombstoneMerger.merge(ts);
      if (mergedTs != null) {
        local.revoke(id, mergedTs);
        suppressed.addAll(tombstoneMerger.suppressCredentials(local.graph(), mergedTs, id));
      }
    }
    ReplicationOrderingObserver.onTombstoneMergePhaseComplete(local.graph());

    if (tombstonesFirst) {
      mergeRotations(local, remotes, allIds, merged);
    }

    return new ReplicationResult(passNumber, suppressed, merged, tombstonesFirst);
  }

  private void mergeRotations(
      RegionStore local, List<RegionStore> remotes, Set<SecretId> ids, List<SecretId> merged) {
    ReplicationOrderingObserver.onRotationMergeStart();
    for (SecretId id : ids) {
      if (local.graph().isRevoked(id)) {
        continue;
      }
      List<SecretVersion> candidates = new ArrayList<>();
      SecretVersion lv = local.activeCredential(id);
      if (lv != null) {
        candidates.add(lv);
      }
      for (RegionStore remote : remotes) {
        SecretVersion rv = remote.activeCredential(id);
        if (rv != null) {
          candidates.add(rv);
        }
      }
      SecretVersion winner = versionMerger.pickWinner(candidates);
      if (winner != null) {
        local.writeVersion(winner);
        merged.add(id);
      }
    }
  }

  private static List<Tombstone> collectTombstones(
      RegionStore local, List<RegionStore> remotes, SecretId id) {
    List<Tombstone> out = new ArrayList<>();
    Tombstone lt = local.tombstone(id);
    if (lt != null) {
      out.add(lt);
    }
    for (RegionStore remote : remotes) {
      Tombstone rt = remote.tombstone(id);
      if (rt != null) {
        out.add(rt);
      }
    }
    return out;
  }
}
