package com.acme.secretrepl.model;

import java.util.List;

/** Outcome of a replication sync pass. */
public record ReplicationResult(
    int passNumber,
    List<SecretId> suppressed,
    List<SecretId> merged,
    boolean tombstonesBeforeRotations) {}
