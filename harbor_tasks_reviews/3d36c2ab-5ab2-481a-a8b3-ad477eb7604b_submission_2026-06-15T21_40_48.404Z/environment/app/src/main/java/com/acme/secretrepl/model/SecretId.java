package com.acme.secretrepl.model;

import java.util.Objects;

/** Opaque secret identifier in the replication mesh. */
public record SecretId(String value) implements Comparable<SecretId> {
  public SecretId {
    Objects.requireNonNull(value, "value");
  }

  @Override
  public int compareTo(SecretId o) {
    return value.compareTo(o.value);
  }

  @Override
  public String toString() {
    return value;
  }
}
