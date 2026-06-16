package com.acme.secretrepl.monitoring;

/** Emits replication metrics (stub for production wiring). */
public final class ReplMetricsEmitter {
  private final ReplicationGauge gauge = new ReplicationGauge();

  public void recordSync(int pass, int merged, int suppressed) {
    gauge.record(pass, merged, suppressed);
  }

  public ReplicationGauge gauge() {
    return gauge;
  }
}
