package com.acme.secretrepl.monitoring;

/** In-memory gauge for replication passes. */
public final class ReplicationGauge {
  private int lastPass;
  private int lastMerged;
  private int lastSuppressed;

  public void record(int pass, int merged, int suppressed) {
    lastPass = pass;
    lastMerged = merged;
    lastSuppressed = suppressed;
  }

  public int lastPass() {
    return lastPass;
  }

  public int lastMerged() {
    return lastMerged;
  }

  public int lastSuppressed() {
    return lastSuppressed;
  }
}
