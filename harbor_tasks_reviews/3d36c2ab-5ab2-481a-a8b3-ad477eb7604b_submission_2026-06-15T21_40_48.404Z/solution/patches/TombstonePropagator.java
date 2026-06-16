package com.acme.secretrepl.replicate;

import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.store.ReplicaGraph;
import com.acme.secretrepl.util.HlcClock;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Queue;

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
          propagateTransitive(graph, id);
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

  private void propagateOneHop(ReplicaGraph graph, SecretId parentId, long epochMs) {
    graph.putTombstone(parentId, new Tombstone(epochMs, true));
    for (SecretId child : graph.dependentsOf(parentId)) {
      if (!graph.isRevoked(child)) {
        graph.putTombstone(child, new Tombstone(epochMs, false));
        graph.removeVersion(child);
      }
    }
  }

  public void propagateTransitive(ReplicaGraph graph, SecretId start) {
    Queue<SecretId> q = new ArrayDeque<>();
    q.add(start);
    long epoch = clock.nowMs();
    Tombstone startTs = graph.getTombstone(start);
    if (startTs != null) {
      epoch = startTs.epochMs();
    }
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
    graph.putTombstone(start, new Tombstone(epoch, true));
  }
}
