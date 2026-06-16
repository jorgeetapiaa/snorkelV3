package com.acme.secretrepl.model;

/** Revocation marker for a secret; epochMs is hybrid-logical-clock time. */
public record Tombstone(long epochMs, boolean propagated) {
  public Tombstone {
    if (epochMs < 0) {
      throw new IllegalArgumentException("epochMs");
    }
  }
}
