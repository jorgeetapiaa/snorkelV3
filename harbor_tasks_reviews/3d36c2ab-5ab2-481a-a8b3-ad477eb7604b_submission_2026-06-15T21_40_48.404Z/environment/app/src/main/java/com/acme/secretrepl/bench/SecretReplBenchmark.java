package com.acme.secretrepl.bench;

import com.acme.secretrepl.SecretReplicaEngine;
import com.acme.secretrepl.model.RegionId;
import com.acme.secretrepl.model.ReplicationResult;
import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.store.RegionStore;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/**
 * End-to-end secret replication smoke for CI. Summary keys: tombstone_authority_ok,
 * rotation_determinism_ok, failover_resurrection_ok, propagation_order_ok.
 */
public final class SecretReplBenchmark {
  public static void main(String[] args) throws Exception {
    if (args.length < 1) {
      System.err.println("usage: SecretReplBenchmark <output-json>");
      System.exit(2);
    }
    Path out = Path.of(args[0]);
    boolean tombstoneAuthorityOk = exerciseTombstoneAuthority();
    boolean rotationDeterminismOk = exerciseRotationDeterminism();
    boolean failoverOk = exerciseFailoverResurrection();
    boolean propagationOrderOk = exercisePropagationOrder();

    JsonObject summary = new JsonObject();
    summary.addProperty("tombstone_authority_ok", tombstoneAuthorityOk);
    summary.addProperty("rotation_determinism_ok", rotationDeterminismOk);
    summary.addProperty("failover_resurrection_ok", failoverOk);
    summary.addProperty("propagation_order_ok", propagationOrderOk);

    JsonObject root = new JsonObject();
    root.add("summary", summary);
    Gson gson = new GsonBuilder().disableHtmlEscaping().setPrettyPrinting().create();
    Files.createDirectories(out.getParent());
    Files.writeString(out, gson.toJson(root));

    boolean ok =
        tombstoneAuthorityOk && rotationDeterminismOk && failoverOk && propagationOrderOk;
    System.exit(ok ? 0 : 1);
  }

  private static boolean exerciseTombstoneAuthority() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("db/password");
    engine.writeVersion(
        new SecretVersion(id, "r1", 1, "cipher-a", 10L));
    engine.local().revoke(id, new com.acme.secretrepl.model.Tombstone(100L, false));
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    remote.writeVersion(new SecretVersion(id, "r-stale", 2, "cipher-b", 5L));
    engine.sync(List.of(remote));
    return engine.local().activeCredential(id) == null;
  }

  private static boolean exerciseRotationDeterminism() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId id = new SecretId("api/key");
    List<SecretVersion> candidates =
        List.of(
            new SecretVersion(id, "rot-z", 2, "cipher-z", 2L),
            new SecretVersion(id, "rot-a", 1, "cipher-a", 1L));
    SecretVersion winner = engine.rotations().resolveConcurrent(engine.local(), candidates);
    return winner != null && winner.rotationId().equals("rot-a");
  }

  private static boolean exerciseFailoverResurrection() throws Exception {
    SecretReplicaEngine stale = SecretReplicaEngine.createDefault(new RegionId("ap-south-1"));
    RegionStore primary = SecretReplicaEngine.newRemote(new RegionId("us-east-1"));
    SecretId id = new SecretId("tls/cert");
    stale.local().revoke(id, new com.acme.secretrepl.model.Tombstone(200L, false));
    primary.writeVersion(new SecretVersion(id, "r-new", 1, "fresh", 100L));
    boolean promoted = stale.failoverPromote(primary, id);
    return !promoted && stale.local().activeCredential(id) == null;
  }

  private static boolean exercisePropagationOrder() throws Exception {
    SecretReplicaEngine engine = SecretReplicaEngine.createDefault(new RegionId("us-east-1"));
    SecretId parent = new SecretId("root/token");
    SecretId child = new SecretId("root/token/child");
    engine.linkDependent(parent, child);
    engine.writeVersion(new SecretVersion(parent, "r0", 1, "p", 1L));
    engine.writeVersion(new SecretVersion(child, "r0", 1, "c", 2L));
    engine.revoke(parent);
    RegionStore remote = SecretReplicaEngine.newRemote(new RegionId("eu-west-1"));
    ReplicationResult result = engine.sync(List.of(remote));
    return result.tombstonesBeforeRotations()
        && engine.local().graph().isRevoked(child);
  }
}
