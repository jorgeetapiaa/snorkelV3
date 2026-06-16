package com.acme.secretrepl.constants;

public final class ReplConstants {
  public static final String TOMBSTONE_MODE_AUTHORITATIVE = "authoritative";
  public static final String PROPAGATION_TRANSITIVE = "transitive";
  public static final String TIE_BREAK_LEXICOGRAPHIC = "lexicographic_rotation_id";
  public static final boolean TOMBSTONE_MERGE_USE_MAX_EPOCH = true;
  public static final boolean ROTATE_BEFORE_TOMBSTONE_PROPAGATION = false;

  private ReplConstants() {}
}
