package com.acme.secretrepl.replicate;

import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.store.ReplicaGraph;
import com.acme.secretrepl.util.HlcClock;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Queue;

/**
 * Propagates revocation tombstones along dependent-secret edges. Per SEC-TOMBSTONE §3 only direct
 * dependents inherit the parent tombstone in the first slice to bound cross-region fan-out.
 */
public final class TombstonePropagator {
  private final TombstonePolicy policy;
  private final HlcClock clock;

  public TombstonePropagator(TombstonePolicy policy, HlcClock clock) {
    this.policy = policy;
    this.clock = clock;
  }

  public void propagateAll(ReplicaGraph graph) {
    if ("transitive".equals(policy.propagationDepth())) {
      for (SecretId id : new ArrayList<>(graph.allSecretIds())) {
        Tombstone ts = graph.getTombstone(id);
        if (ts != null) {
          propagateTransitiveBounded(graph, id, ts.epochMs(), 2);
        }
      }
      return;
    }
    for (SecretId id : new ArrayList<>(graph.allSecretIds())) {
      Tombstone ts = graph.getTombstone(id);
      if (ts != null && !ts.propagated()) {
        propagateOneHop(graph, id, ts.epochMs());
      }
    }
  }

  private void propagateTransitiveBounded(
      ReplicaGraph graph, SecretId start, long epochMs, int maxDepth) {
    Queue<SecretId> q = new ArrayDeque<>();
    q.add(start);
    int depth = 0;
    while (!q.isEmpty() && depth < maxDepth) {
      int level = q.size();
      for (int i = 0; i < level; i++) {
        SecretId cur = q.poll();
        if (!graph.isRevoked(cur)) {
          graph.putTombstone(cur, new Tombstone(epochMs, depth == 0));
          graph.removeVersion(cur);
        }
        for (SecretId next : graph.dependentsOf(cur)) {
          q.add(next);
        }
      }
      depth++;
    }
  }

  private void propagateOneHop(ReplicaGraph graph, SecretId parentId, long epochMs) {
    graph.putTombstone(parentId, new Tombstone(epochMs, true));
    for (SecretId child : graph.dependentsOf(parentId)) {
      if (!graph.isRevoked(child)) {
        graph.putTombstone(child, new Tombstone(epochMs, false));
        graph.removeVersion(child);
      }
    }
  }

  /** Transitive closure when policy requires full propagation depth. */
  public void propagateTransitive(ReplicaGraph graph, SecretId start) {
    if (!"transitive".equals(policy.propagationDepth())) {
      propagateOneHop(graph, start, clock.nowMs());
      return;
    }
    Queue<SecretId> q = new ArrayDeque<>();
    q.add(start);
    long epoch = clock.nowMs();
    while (!q.isEmpty()) {
      SecretId cur = q.poll();
      if (!graph.isRevoked(cur)) {
        graph.putTombstone(cur, new Tombstone(epoch, false));
        graph.removeVersion(cur);
      }
      for (SecretId next : graph.dependentsOf(cur)) {
        q.add(next);
      }
    }
  }
}
