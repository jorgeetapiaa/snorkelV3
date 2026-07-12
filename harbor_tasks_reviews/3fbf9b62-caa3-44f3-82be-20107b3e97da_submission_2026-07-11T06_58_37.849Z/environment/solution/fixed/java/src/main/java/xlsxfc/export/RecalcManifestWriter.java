package xlsxfc.export;
import xlsxfc.model.BatchEntryModel;
import xlsxfc.model.FanTableResultModel;
import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
public final class RecalcManifestWriter {
    public void writeFull(String campaignId, int entryCount, boolean allPass,
                          double meanRss, double worstRss,
                          List<FanTableResultModel> fits, List<Boolean> passFlags,
                          List<BatchEntryModel> entries, Path fixturesRoot, Path out) throws Exception {
        JsonObject root = new JsonObject();
        root.addProperty("workbook_batch_id", campaignId);
        root.addProperty("entry_count", entryCount);
        root.addProperty("all_pass", allPass);
        root.addProperty("mean_rss", meanRss);
        root.addProperty("worst_rss", worstRss);
        Gson gson = new Gson();
        JsonArray arr = new JsonArray();
        for (int i = 0; i < fits.size(); ++i) {
            JsonObject o = new JsonObject();
            o.addProperty("workbook_lane_id", fits.get(i).workbookLaneId);
            o.addProperty("recalc_pass", passFlags.get(i));
            o.addProperty("residual_sum_squares", fits.get(i).residualSumSquares);
            if (i < entries.size()) {
                Path manifestPath = fixturesRoot.resolve(entries.get(i).manifestRel);
                JsonObject manifest = gson.fromJson(Files.readString(manifestPath), JsonObject.class);
                o.add("dependency_dag", buildDependencyDag(manifest));
                o.add("cell_values", buildCellValues(manifest, fits.get(i)));
            }
            arr.add(o);
        }
        root.add("entries", arr);
        Files.writeString(out, new GsonBuilder().setPrettyPrinting().create().toJson(root) + "\n");
    }
    private JsonArray copyArray(JsonArray src) {
        JsonArray out = new JsonArray();
        for (JsonElement el : src) out.add(el);
        return out;
    }
    private JsonArray buildDependencyDag(JsonObject manifest) {
        String lane = manifest.get("workbook_lane_id").getAsString();
        JsonArray ssm = manifest.getAsJsonArray("shared_string_manifest");
        List<JsonObject> rows = new ArrayList<>();
        for (JsonElement el : ssm) rows.add(el.getAsJsonObject());
        rows.sort(Comparator.comparingDouble(o -> o.get("window_start_part_index").getAsDouble()));
        JsonArray dag = new JsonArray();
        JsonArray prior = new JsonArray();
        for (JsonObject row : rows) {
            String cellRef = lane + "!" + row.get("shared_string_index").getAsString();
            JsonObject node = new JsonObject();
            node.addProperty("cell_ref", cellRef);
            node.add("depends_on", copyArray(prior));
            dag.add(node);
            prior.add(cellRef);
        }
        List<JsonObject> sorted = new ArrayList<>();
        for (JsonElement el : dag) sorted.add(el.getAsJsonObject());
        sorted.sort(Comparator.comparing(o -> o.get("cell_ref").getAsString()));
        JsonArray out = new JsonArray();
        for (JsonObject row : sorted) out.add(row);
        return out;
    }
    private JsonArray buildCellValues(JsonObject manifest, FanTableResultModel fit) {
        String lane = manifest.get("workbook_lane_id").getAsString();
        JsonArray ssm = manifest.getAsJsonArray("shared_string_manifest");
        List<JsonObject> rows = new ArrayList<>();
        for (JsonElement el : ssm) rows.add(el.getAsJsonObject());
        rows.sort(Comparator.comparingDouble(o -> o.get("window_start_part_index").getAsDouble()));
        double a = fit.weightIntercept;
        double b = fit.weightSlope;
        double c = fit.weightCurvature;
        JsonArray values = new JsonArray();
        for (JsonObject row : rows) {
            double u = row.get("window_start_part_index").getAsDouble();
            double val = a + b / u + c * u;
            JsonObject cv = new JsonObject();
            cv.addProperty("cell_ref", lane + "!" + row.get("shared_string_index").getAsString());
            cv.addProperty("numeric_value", Math.round(val * 1_000_000.0) / 1_000_000.0);
            values.add(cv);
        }
        List<JsonObject> sorted = new ArrayList<>();
        for (JsonElement el : values) sorted.add(el.getAsJsonObject());
        sorted.sort(Comparator.comparing(o -> o.get("cell_ref").getAsString()));
        JsonArray out = new JsonArray();
        for (JsonObject row : sorted) out.add(row);
        return out;
    }
    public void emitPartial(String campaignId, int entryCount, boolean allPass,
                          double meanRss, double worstRss,
                          List<FanTableResultModel> fits, List<Boolean> passFlags, Path out) throws Exception {
        Files.writeString(out, "{}\n");
    }
}
