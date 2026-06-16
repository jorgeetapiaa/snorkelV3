package com.acme.secretrepl.observe;

import com.acme.secretrepl.model.SecretId;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/** Test hook for failover tombstone visibility. */
public final class TombstoneVisibilityObserver {
  private static final List<Consumer<SecretId>> failoverListeners = new ArrayList<>();

  private TombstoneVisibilityObserver() {}

  public static void onFailoverStart(SecretId id) {
    for (Consumer<SecretId> listener : failoverListeners) {
      listener.accept(id);
    }
  }

  public static void addFailoverListener(Consumer<SecretId> listener) {
    failoverListeners.add(listener);
  }

  public static void clearListeners() {
    failoverListeners.clear();
  }
}
