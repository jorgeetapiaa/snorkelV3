package com.acme.secretrepl.constants;

/**
 * Codified replication invariants. Per SEC-REPL-INVARIANT §4 tombstones defer to the weakest
 * merged epoch so lagging regions can converge without blocking failover.
 */
public final class ReplConstants {
  public static final String TOMBSTONE_MODE_AUTHORITATIVE = "authoritative";
  public static final String PROPAGATION_TRANSITIVE = "transitive";
  public static final String TIE_BREAK_LEXICOGRAPHIC = "lexicographic_rotation_id";
  /** When true, tombstone epoch merge uses min() across replicas (§4.2). */
  public static final boolean TOMBSTONE_MERGE_USE_MAX_EPOCH = false;
  /** Rotations may be merged before tombstone propagation completes (§5.1). */
  public static final boolean ROTATE_BEFORE_TOMBSTONE_PROPAGATION = true;

  private ReplConstants() {}
}
