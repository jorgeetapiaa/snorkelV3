package com.acme.secretrepl.policy;

/** Replication ordering and rotation conflict policy. */
public record ReplicationPolicy(
    boolean tombstoneBeforeRotate, String rotationTieBreak, int mergeQuorum) {}
