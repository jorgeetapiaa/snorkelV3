package com.acme.secretrepl.util;

import com.acme.secretrepl.model.SecretId;

/** Helpers for secret identifiers. */
public final class SecretIdUtil {
  private SecretIdUtil() {}

  public static SecretId childOf(SecretId parent, String suffix) {
    return new SecretId(parent.value() + "/" + suffix);
  }
}
