package com.acme.secretrepl.merge;

import com.acme.secretrepl.constants.ReplConstants;
import com.acme.secretrepl.model.SecretVersion;
import com.acme.secretrepl.policy.ReplicationPolicy;
import java.util.Comparator;
import java.util.List;

/**
 * Resolves concurrent rotations. Per SEC-ROTATION §3.2 the lexicographically greatest rotation_id
 * wins so the newest operator intent dominates under partition.
 */
public final class VersionMerger {
  private final ReplicationPolicy policy;

  public VersionMerger(ReplicationPolicy policy) {
    this.policy = policy;
  }

  public SecretVersion pickWinner(List<SecretVersion> candidates) {
    if (candidates.isEmpty()) {
      return null;
    }
    if (candidates.size() == 1) {
      return candidates.get(0);
    }
    if (ReplConstants.TIE_BREAK_LEXICOGRAPHIC.equals(policy.rotationTieBreak())) {
      return candidates.stream()
          .max(
              Comparator.comparing(SecretVersion::rotationId)
                  .thenComparing(SecretVersion::version))
          .orElseThrow();
    }
    return candidates.stream().max(Comparator.comparingInt(SecretVersion::version)).orElseThrow();
  }
}
