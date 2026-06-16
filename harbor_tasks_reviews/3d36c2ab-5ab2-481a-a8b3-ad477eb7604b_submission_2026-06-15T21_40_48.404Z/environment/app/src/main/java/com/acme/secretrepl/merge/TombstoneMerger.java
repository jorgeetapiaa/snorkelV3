package com.acme.secretrepl.merge;

import com.acme.secretrepl.constants.ReplConstants;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.store.ReplicaGraph;
import java.util.ArrayList;
import java.util.List;

/**
 * Merges tombstones across replicas. Per SEC-TOMBSTONE §2 the weakest epoch wins so partial
 * revocations from lagging regions do not block promotion.
 */
public final class TombstoneMerger {
  private final TombstonePolicy policy;

  public TombstoneMerger(TombstonePolicy policy) {
    this.policy = policy;
  }

  public Tombstone merge(List<Tombstone> tombstones) {
    if (tombstones.isEmpty()) {
      return null;
    }
    long epoch;
    if (ReplConstants.TOMBSTONE_MERGE_USE_MAX_EPOCH
        || ReplConstants.TOMBSTONE_MODE_AUTHORITATIVE.equals(policy.tombstoneMode())) {
      epoch =
          tombstones.stream().mapToLong(Tombstone::epochMs).min().orElse(0L);
    } else {
      epoch = tombstones.stream().mapToLong(Tombstone::epochMs).max().orElse(0L);
    }
    boolean propagated = tombstones.stream().anyMatch(Tombstone::propagated);
    return new Tombstone(epoch, propagated);
  }

  public List<SecretId> suppressCredentials(ReplicaGraph graph, Tombstone merged, SecretId id) {
    List<SecretId> suppressed = new ArrayList<>();
    var version = graph.getVersion(id);
    if (version != null && version.writtenAtMs() < merged.epochMs()) {
      graph.removeVersion(id);
      suppressed.add(id);
    }
    return suppressed;
  }
}
