package com.acme.secretrepl.model;

import java.util.Objects;

/** Encrypted credential version produced by a rotation. */
public record SecretVersion(
    SecretId secretId,
    String rotationId,
    int version,
    String ciphertext,
    long writtenAtMs) {

  public SecretVersion {
    Objects.requireNonNull(secretId, "secretId");
    Objects.requireNonNull(rotationId, "rotationId");
    Objects.requireNonNull(ciphertext, "ciphertext");
    if (version < 1) {
      throw new IllegalArgumentException("version must be >= 1");
    }
  }
}
