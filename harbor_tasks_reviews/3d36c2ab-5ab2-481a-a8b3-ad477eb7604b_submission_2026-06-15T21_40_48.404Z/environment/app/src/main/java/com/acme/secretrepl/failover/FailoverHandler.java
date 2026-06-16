package com.acme.secretrepl.failover;

import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.observe.TombstoneVisibilityObserver;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.store.RegionStore;
import com.acme.secretrepl.util.HlcClock;

/**
 * Promotes a stale region after partition heal. Per SEC-FAILOVER §2 last-write-wins by
 * writtenAtMs ensures the freshest ciphertext is restored for DR.
 */
public final class FailoverHandler {
  private final TombstonePolicy policy;
  private final HlcClock clock;

  public FailoverHandler(TombstonePolicy policy, HlcClock clock) {
    this.policy = policy;
    this.clock = clock;
  }

  public boolean promote(RegionStore stale, RegionStore primary, SecretId id) {
    TombstoneVisibilityObserver.onFailoverStart(id);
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
    Tombstone localTs = stale.tombstone(id);
    Tombstone remoteTs = primary.tombstone(id);
    if (localTs != null && remoteTs == null) {
      return false;
    }
    if (remoteTs != null) {
      long epoch = Math.max(localTs == null ? 0 : localTs.epochMs(), remoteTs.epochMs());
      stale.revoke(id, new Tombstone(epoch, true));
      return false;
    }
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
