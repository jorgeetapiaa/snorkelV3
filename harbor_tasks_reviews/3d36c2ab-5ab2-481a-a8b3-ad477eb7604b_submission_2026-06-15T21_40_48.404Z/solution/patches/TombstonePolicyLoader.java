package com.acme.secretrepl.policy;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

public final class TombstonePolicyLoader {
  private TombstonePolicyLoader() {}

  public static TombstonePolicy loadPrimary(Path primaryPath) throws IOException {
    Gson gson = new Gson();
    JsonObject primary =
        gson.fromJson(Files.readString(primaryPath, StandardCharsets.UTF_8), JsonObject.class);
    String mode = primary.get("tombstone_mode").getAsString();
    String depth = primary.get("propagation_depth").getAsString();
    long grace = primary.get("failover_grace_ms").getAsLong();
    return new TombstonePolicy(mode, depth, grace);
  }
}
