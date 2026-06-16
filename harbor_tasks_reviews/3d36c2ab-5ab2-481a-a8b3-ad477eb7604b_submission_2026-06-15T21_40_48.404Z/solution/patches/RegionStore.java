package com.acme.secretrepl.store;

import com.acme.secretrepl.model.RegionId;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;

public final class RegionStore {
  private final RegionId regionId;
  private final ReplicaGraph graph;

  public RegionStore(RegionId regionId, ReplicaGraph graph) {
    this.regionId = regionId;
    this.graph = graph;
  }

  public RegionId regionId() {
    return regionId;
  }

  public ReplicaGraph graph() {
    return graph;
  }

  public void writeVersion(SecretVersion version) {
    graph.putVersion(version);
  }

  public void revoke(SecretId id, Tombstone tombstone) {
    graph.putTombstone(id, tombstone);
    graph.removeVersion(id);
  }

  public SecretVersion activeCredential(SecretId id) {
    if (graph.isRevoked(id)) {
      return null;
    }
    return graph.getVersion(id);
  }

  public Tombstone tombstone(SecretId id) {
    return graph.getTombstone(id);
  }
}
