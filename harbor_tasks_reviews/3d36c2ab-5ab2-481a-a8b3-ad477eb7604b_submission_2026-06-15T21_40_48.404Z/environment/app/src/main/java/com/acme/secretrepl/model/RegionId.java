package com.acme.secretrepl.model;

import java.util.Objects;

/** Geographic cluster identifier. */
public record RegionId(String value) implements Comparable<RegionId> {
  public RegionId {
    Objects.requireNonNull(value, "value");
  }

  @Override
  public int compareTo(RegionId o) {
    return value.compareTo(o.value);
  }
}
