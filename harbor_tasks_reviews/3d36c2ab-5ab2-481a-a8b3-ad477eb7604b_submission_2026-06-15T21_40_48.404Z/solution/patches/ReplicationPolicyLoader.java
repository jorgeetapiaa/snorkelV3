package com.acme.secretrepl.policy;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

public final class ReplicationPolicyLoader {
  private ReplicationPolicyLoader() {}

  public static ReplicationPolicy loadPrimary(Path primaryPath) throws IOException {
    Gson gson = new Gson();
    JsonObject primary =
        gson.fromJson(Files.readString(primaryPath, StandardCharsets.UTF_8), JsonObject.class);
    boolean tombstoneFirst = primary.get("tombstone_before_rotate").getAsBoolean();
    String tieBreak = primary.get("rotation_tie_break").getAsString();
    int quorum = primary.get("merge_quorum").getAsInt();
    return new ReplicationPolicy(tombstoneFirst, tieBreak, quorum);
  }
}
