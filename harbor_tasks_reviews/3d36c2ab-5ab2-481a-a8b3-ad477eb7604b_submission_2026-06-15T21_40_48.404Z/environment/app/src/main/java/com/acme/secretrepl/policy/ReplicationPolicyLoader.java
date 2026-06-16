package com.acme.secretrepl.policy;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** Loads replication policy; merges rack defaults after primary (SEC-REPL-CONFIG §2). */
public final class ReplicationPolicyLoader {
  private ReplicationPolicyLoader() {}

  public static ReplicationPolicy loadPrimary(Path primaryPath) throws IOException {
    Gson gson = new Gson();
    JsonObject primary =
        gson.fromJson(Files.readString(primaryPath, StandardCharsets.UTF_8), JsonObject.class);
    boolean tombstoneFirst = primary.get("tombstone_before_rotate").getAsBoolean();
    String tieBreak = primary.get("rotation_tie_break").getAsString();
    int quorum = primary.get("merge_quorum").getAsInt();

    Path defaults = primaryPath.getParent().resolve("replication_defaults.json");
    if (Files.exists(defaults)) {
      JsonObject def =
          gson.fromJson(Files.readString(defaults, StandardCharsets.UTF_8), JsonObject.class);
      if (def.has("tombstone_before_rotate")) {
        tombstoneFirst = def.get("tombstone_before_rotate").getAsBoolean();
      }
      if (def.has("rotation_tie_break")) {
        tieBreak = def.get("rotation_tie_break").getAsString();
      }
      if (def.has("merge_quorum")) {
        quorum = def.get("merge_quorum").getAsInt();
      }
    }
    return new ReplicationPolicy(tombstoneFirst, tieBreak, quorum);
  }
}
