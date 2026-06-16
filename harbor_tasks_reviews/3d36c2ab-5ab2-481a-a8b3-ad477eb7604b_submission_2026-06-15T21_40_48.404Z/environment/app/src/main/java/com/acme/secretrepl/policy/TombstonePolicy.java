package com.acme.secretrepl.policy;

/** Tombstone propagation and failover grace policy. */
public record TombstonePolicy(String tombstoneMode, String propagationDepth, long failoverGraceMs) {}
