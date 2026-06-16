package com.acme.secretrepl.config;

import com.acme.secretrepl.policy.ReplicationPolicy;
import com.acme.secretrepl.policy.ReplicationPolicyLoader;
import com.acme.secretrepl.policy.TombstonePolicy;
import com.acme.secretrepl.policy.TombstonePolicyLoader;
import java.nio.file.Path;

/** Loads replication and tombstone policies from /app/config. */
public final class SecretReplConfig {
  private final ReplicationPolicy replicationPolicy;
  private final TombstonePolicy tombstonePolicy;

  private SecretReplConfig(ReplicationPolicy replicationPolicy, TombstonePolicy tombstonePolicy) {
    this.replicationPolicy = replicationPolicy;
    this.tombstonePolicy = tombstonePolicy;
  }

  public static SecretReplConfig loadDefault() throws Exception {
    Path configDir = Path.of("/app/config");
    ReplicationPolicy repl =
        ReplicationPolicyLoader.loadPrimary(configDir.resolve("replication_policy.json"));
    TombstonePolicy tomb =
        TombstonePolicyLoader.loadPrimary(configDir.resolve("tombstone_policy.json"));
    return new SecretReplConfig(repl, tomb);
  }

  public ReplicationPolicy replicationPolicy() {
    return replicationPolicy;
  }

  public TombstonePolicy tombstonePolicy() {
    return tombstonePolicy;
  }
}
