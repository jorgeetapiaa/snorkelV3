package com.acme.secretrepl.failover;

import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.observe.TombstoneVisibilityObserver;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.store.RegionStore;
import com.acme.secretrepl.util.HlcClock;

public final class FailoverHandler {
  private final TombstonePolicy policy;
  private final HlcClock clock;

  public FailoverHandler(TombstonePolicy policy, HlcClock clock) {
    this.policy = policy;
    this.clock = clock;
  }

  public boolean promote(RegionStore stale, RegionStore primary, SecretId id) {
    TombstoneVisibilityObserver.onFailoverStart(id);
    Tombstone localTs = stale.tombstone(id);
    if (localTs != null) {
      return false;
    }
    Tombstone remoteTs = primary.tombstone(id);
    if (remoteTs != null) {
      stale.revoke(id, remoteTs);
      return false;
    }
    SecretVersion remote = primary.activeCredential(id);
    if (remote == null) {
      return false;
    }
    SecretVersion local = stale.activeCredential(id);
    if (local == null || remote.writtenAtMs() >= local.writtenAtMs()) {
      stale.writeVersion(remote);
      sleepGrace();
      return true;
    }
    return false;
  }

  public boolean promoteRespectingRevocation(RegionStore stale, RegionStore primary, SecretId id) {
    return promote(stale, primary, id);
  }

  private void sleepGrace() {
    try {
      Thread.sleep(policy.failoverGraceMs());
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    }
  }
}
