package com.acme.secretrepl.observe;

import com.acme.secretrepl.store.ReplicaGraph;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/** Test hooks for replication phase ordering (tombstone merge vs rotation merge). */
public final class ReplicationOrderingObserver {
  private static final List<Consumer<ReplicaGraph>> tombstonesAppliedListeners = new ArrayList<>();
  private static final List<Runnable> rotationMergeStartListeners = new ArrayList<>();
  private static volatile boolean tombstoneMergePhaseComplete;

  private ReplicationOrderingObserver() {}

  public static void reset() {
    tombstonesAppliedListeners.clear();
    rotationMergeStartListeners.clear();
    tombstoneMergePhaseComplete = false;
  }

  public static void onTombstonesApplied(ReplicaGraph graph) {
    for (Consumer<ReplicaGraph> listener : tombstonesAppliedListeners) {
      listener.accept(graph);
    }
  }

  /** Fired after tombstone propagation, merge, and credential suppression finish. */
  public static void onTombstoneMergePhaseComplete(ReplicaGraph graph) {
    tombstoneMergePhaseComplete = true;
    onTombstonesApplied(graph);
  }

  /** Fired immediately before the rotation merge loop begins. */
  public static void onRotationMergeStart() {
    for (Runnable listener : rotationMergeStartListeners) {
      listener.run();
    }
  }

  public static boolean isTombstoneMergePhaseComplete() {
    return tombstoneMergePhaseComplete;
  }

  public static void addListener(Consumer<ReplicaGraph> listener) {
    tombstonesAppliedListeners.add(listener);
  }

  public static void addRotationMergeStartListener(Runnable listener) {
    rotationMergeStartListeners.add(listener);
  }

  public static void clearListeners() {
    reset();
  }
}
