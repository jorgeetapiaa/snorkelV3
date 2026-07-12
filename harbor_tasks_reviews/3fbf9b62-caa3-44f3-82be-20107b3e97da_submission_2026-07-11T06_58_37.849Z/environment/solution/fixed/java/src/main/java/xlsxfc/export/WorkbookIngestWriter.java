package xlsxfc.export;
import xlsxfc.model.*;
import com.google.gson.*;
import java.nio.file.*;
public final class WorkbookIngestWriter {
    public void writeFull(RoundScoreResultModel r, Path out) throws Exception {
        JsonObject root = new JsonObject();
        root.addProperty("workbook_lane_id", r.workbookLaneId);
        root.addProperty("recalc_window", r.l2NormCap);
        root.addProperty("total_formula_cells", r.totalGarbageCells);
        if (r.persistenceSlot != null) root.addProperty("persistence_slot", r.persistenceSlot);
        JsonArray shared_string_manifest = new JsonArray();
        for (ScoredPatternModel p : r.shared_string_manifest) {
            JsonObject o = new JsonObject();
            o.addProperty("shared_string_index", p.toneId);
            o.addProperty("cell_weight", p.peakGradNorm);
            o.addProperty("formula_token", p.formula_token);
            o.addProperty("cache_share_pct", p.componentWeightPct);
            shared_string_manifest.add(o);
        }
        root.add("shared_string_manifest", shared_string_manifest);
        Files.writeString(out, new GsonBuilder().setPrettyPrinting().create().toJson(root) + "\n");
    }
}
