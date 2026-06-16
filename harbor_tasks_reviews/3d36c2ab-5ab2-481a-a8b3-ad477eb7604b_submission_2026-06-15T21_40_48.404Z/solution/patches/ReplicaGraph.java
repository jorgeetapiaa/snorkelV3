package com.acme.secretrepl.store;

import com.acme.secretrepl.model.SecretId;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.model.Tombstone;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

public final class ReplicaGraph {
  private final Map<SecretId, SecretVersion> versions = new HashMap<>();
  private final Map<SecretId, Tombstone> tombstones = new HashMap<>();
  private final Map<SecretId, Set<SecretId>> dependents = new HashMap<>();

  public void putVersion(SecretVersion version) {
    versions.put(version.secretId(), version);
  }

  public SecretVersion getVersion(SecretId id) {
    return versions.get(id);
  }

  public void putTombstone(SecretId id, Tombstone tombstone) {
    tombstones.put(id, tombstone);
  }

  public Tombstone getTombstone(SecretId id) {
    return tombstones.get(id);
  }

  public boolean isRevoked(SecretId id) {
    return tombstones.containsKey(id);
  }

  public void linkDependent(SecretId parent, SecretId child) {
    dependents.computeIfAbsent(parent, k -> new HashSet<>()).add(child);
  }

  public Set<SecretId> dependentsOf(SecretId parent) {
    return dependents.getOrDefault(parent, Set.of());
  }

  public Set<SecretId> allSecretIds() {
    HashSet<SecretId> ids = new HashSet<>(versions.keySet());
    ids.addAll(tombstones.keySet());
    return ids;
  }

  public void removeVersion(SecretId id) {
    versions.remove(id);
  }
}
