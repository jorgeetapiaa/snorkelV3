package com.acme.secretrepl.rotate;

import com.acme.secretrepl.merge.VersionMerger;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.store.RegionStore;
import com.acme.secretrepl.util.HlcClock;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Coordinates concurrent credential rotations within one region. */
public final class RotationCoordinator {
  private final VersionMerger merger;
  private final HlcClock clock;
  private static volatile CountDownLatch rotationGate;

  public RotationCoordinator(VersionMerger merger, HlcClock clock) {
    this.merger = merger;
    this.clock = clock;
  }

  public static void setRotationGate(CountDownLatch latch) {
    rotationGate = latch;
  }

  public static void clearRotationGate() {
    rotationGate = null;
  }

  public SecretVersion rotate(RegionStore store, SecretId id, String rotationId, String ciphertext) {
    awaitGate();
    SecretVersion current = store.activeCredential(id);
    int nextVersion = current == null ? 1 : current.version();
    if (current != null && current.rotationId().equals(rotationId)) {
      nextVersion = current.version();
    } else if (current != null) {
      nextVersion = current.version() + 1;
    }
    SecretVersion proposed =
        new SecretVersion(id, rotationId, nextVersion, ciphertext, clock.nowMs());
    store.writeVersion(proposed);
    return proposed;
  }

  public SecretVersion resolveConcurrent(
      RegionStore store, List<SecretVersion> inflight) throws Exception {
    if (inflight.size() <= 1) {
      return inflight.isEmpty() ? null : inflight.get(0);
    }
    SecretVersion winner = inflight.get(0);
    store.writeVersion(winner);
    return winner;
  }

  public Future<SecretVersion> rotateAsync(
      ExecutorService pool, RegionStore store, SecretId id, String rotationId, String ciphertext) {
    return pool.submit(() -> rotate(store, id, rotationId, ciphertext));
  }

  /** Runs two rotations concurrently and returns the merged winner. */
  public SecretVersion raceRotations(
      RegionStore store, SecretId id, String rotA, String rotB, String cipherA, String cipherB)
      throws Exception {
    ExecutorService pool = Executors.newFixedThreadPool(2);
    try {
      Future<SecretVersion> fa = rotateAsync(pool, store, id, rotA, cipherA);
      Future<SecretVersion> fb = rotateAsync(pool, store, id, rotB, cipherB);
      List<SecretVersion> inflight = List.of(fa.get(5, TimeUnit.SECONDS), fb.get(5, TimeUnit.SECONDS));
      return resolveConcurrent(store, inflight);
    } finally {
      pool.shutdownNow();
    }
  }

  private static void awaitGate() {
    CountDownLatch latch = rotationGate;
    if (latch != null) {
      try {
        latch.await();
      } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
      }
    }
  }

  /** Tracks in-flight rotation ids per secret for tests. */
  public static final class InflightTracker {
    private final ConcurrentHashMap<SecretId, AtomicReference<String>> inflight =
        new ConcurrentHashMap<>();

    public void begin(SecretId id, String rotationId) {
      inflight.put(id, new AtomicReference<>(rotationId));
    }

    public void end(SecretId id) {
      inflight.remove(id);
    }

    public boolean hasInflight(SecretId id) {
      return inflight.containsKey(id);
    }

    public List<String> rotationIds(SecretId id) {
      AtomicReference<String> ref = inflight.get(id);
      return ref == null ? List.of() : List.of(ref.get());
    }
  }
}
