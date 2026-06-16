package com.acme.secretrepl;

import com.acme.secretrepl.config.SecretReplConfig;
import com.acme.secretrepl.failover.FailoverHandler;
import com.acme.secretrepl.merge.TombstoneMerger;
import com.acme.secretrepl.merge.VersionMerger;
import com.acme.secretrepl.model.RegionId;
import com.acme.secretrepl.model.ReplicationResult;
import com.acme.secretrepl.model.RootAnchor;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import com.acme.secretrepl.replicate.ReplicationPipeline;
import com.acme.secretrepl.replicate.TombstonePropagator;
import com.acme.secretrepl.rotate.RotationCoordinator;
import com.acme.secretrepl.store.RegionStore;
import com.acme.secretrepl.store.ReplicaGraph;
import com.acme.secretrepl.util.HlcClock;
import java.util.List;

/** Facade for multi-region encrypted secret replication. */
public final class SecretReplicaEngine {
  private final SecretReplConfig config;
  private final RegionStore local;
  private final ReplicationPipeline pipeline;
  private final RotationCoordinator rotations;
  private final FailoverHandler failover;
  private final TombstonePropagator propagator;
  private final HlcClock clock;

  private SecretReplicaEngine(
      SecretReplConfig config,
      RegionStore local,
      ReplicationPipeline pipeline,
      RotationCoordinator rotations,
      FailoverHandler failover,
      TombstonePropagator propagator,
      HlcClock clock) {
    this.config = config;
    this.local = local;
    this.pipeline = pipeline;
    this.rotations = rotations;
    this.failover = failover;
    this.propagator = propagator;
    this.clock = clock;
  }

  public static SecretReplicaEngine createDefault(RegionId localRegion) throws Exception {
    SecretReplConfig config = SecretReplConfig.loadDefault();
    HlcClock clock = new HlcClock();
    ReplicaGraph graph = new ReplicaGraph();
    RegionStore store = new RegionStore(localRegion, graph);
    TombstonePropagator propagator = new TombstonePropagator(config.tombstonePolicy(), clock);
    TombstoneMerger tombstoneMerger = new TombstoneMerger(config.tombstonePolicy());
    VersionMerger versionMerger = new VersionMerger(config.replicationPolicy());
    ReplicationPipeline pipeline =
        new ReplicationPipeline(config, propagator, tombstoneMerger, versionMerger);
    RotationCoordinator rotations = new RotationCoordinator(versionMerger, clock);
    FailoverHandler failover = new FailoverHandler(config.tombstonePolicy(), clock);
    return new SecretReplicaEngine(
        config, store, pipeline, rotations, failover, propagator, clock);
  }

  public SecretReplConfig config() {
    return config;
  }

  public RegionStore local() {
    return local;
  }

  public ReplicationPipeline pipeline() {
    return pipeline;
  }

  public RotationCoordinator rotations() {
    return rotations;
  }

  public FailoverHandler failover() {
    return failover;
  }

  public TombstonePropagator propagator() {
    return propagator;
  }

  public void linkDependent(SecretId parent, SecretId child) {
    local.graph().linkDependent(parent, child);
  }

  public void writeVersion(SecretVersion version) {
    local.writeVersion(version);
  }

  public void revoke(SecretId id) {
    local.revoke(id, new Tombstone(clock.nowMs(), false));
  }

  public ReplicationResult sync(List<RegionStore> remotes) {
    return pipeline.sync(local, remotes);
  }

  public SecretVersion rotate(SecretId id, String rotationId, String ciphertext) {
    return rotations.rotate(local, id, rotationId, ciphertext);
  }

  public boolean failoverPromote(RegionStore primary, SecretId id) {
    return failover.promote(local, primary, id);
  }

  public static RegionStore newRemote(RegionId regionId) {
    return new RegionStore(regionId, new ReplicaGraph());
  }
}
