package com.acme.secretrepl.policy;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** Loads tombstone policy; merges defaults overlay (SEC-TOMBSTONE-CONFIG §1). */
public final class TombstonePolicyLoader {
  private TombstonePolicyLoader() {}

  public static TombstonePolicy loadPrimary(Path primaryPath) throws IOException {
    Gson gson = new Gson();
    JsonObject primary =
        gson.fromJson(Files.readString(primaryPath, StandardCharsets.UTF_8), JsonObject.class);
    String mode = primary.get("tombstone_mode").getAsString();
    String depth = primary.get("propagation_depth").getAsString();
    long grace = primary.get("failover_grace_ms").getAsLong();

    Path defaults = primaryPath.getParent().resolve("tombstone_defaults.json");
    if (Files.exists(defaults)) {
      JsonObject def =
          gson.fromJson(Files.readString(defaults, StandardCharsets.UTF_8), JsonObject.class);
      if (def.has("tombstone_mode")) {
        mode = def.get("tombstone_mode").getAsString();
      }
      if (def.has("propagation_depth")) {
        depth = def.get("propagation_depth").getAsString();
      }
      if (def.has("failover_grace_ms")) {
        grace = def.get("failover_grace_ms").getAsLong();
      }
    }
    return new TombstonePolicy(mode, depth, grace);
  }
}
