package com.acme.secretrepl.util;

import java.util.concurrent.atomic.AtomicLong;

/** Hybrid logical clock for cross-region ordering. */
public final class HlcClock {
  private final AtomicLong counter = new AtomicLong(1);

  public long nowMs() {
    return counter.getAndIncrement();
  }

  public void advanceTo(long ms) {
    counter.updateAndGet(cur -> Math.max(cur, ms + 1));
  }
}
