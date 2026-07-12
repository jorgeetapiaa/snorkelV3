package xlsxfc.io;
import com.google.gson.*;
import xlsxfc.model.*;
import java.nio.file.*;
import java.util.*;
public final class ManifestReader {
    public EncounterManifestModel read(Path path) throws Exception {
        JsonObject o = JsonParser.parseString(Files.readString(path)).getAsJsonObject();
        EncounterManifestModel m = new EncounterManifestModel();
        m.workbookLaneId = o.get("workbook_lane_id").getAsString();
        m.bracketId = o.get("sheet_profile_id").getAsString();
        m.dPUm = o.get("bonus_multiplier").getAsDouble();
        m.l2NormCap = o.get("recalc_window").getAsDouble();
        JsonArray arr = o.getAsJsonArray("shared_string_manifest");
        List<ScoringPatternModel> shared_string_manifest = new ArrayList<>();
        for (JsonElement el : arr) {
            JsonObject pk = el.getAsJsonObject();
            ScoringPatternModel w = new ScoringPatternModel();
            w.toneId = pk.get("shared_string_index").getAsString();
            w.componentClassId = pk.get("window_start_part_index").getAsDouble();
            w.componentPriority = pk.get("garbage_row_priority").getAsDouble();
            shared_string_manifest.add(w);
        }
        m.shared_string_manifest = shared_string_manifest.toArray(new ScoringPatternModel[0]);
        m.globalPlayerCount = o.has("global_player_count") ? o.get("global_player_count").getAsInt() : m.shared_string_manifest.length;
        return m;
    }
}
