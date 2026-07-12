package xlsxfc.io;
import com.google.gson.*;
import xlsxfc.model.*;
import java.nio.file.*;
import java.util.*;
public final class BatchManifestReader {
    public BatchCampaignModel read(Path path) throws Exception {
        JsonObject o = JsonParser.parseString(Files.readString(path)).getAsJsonObject();
        BatchCampaignModel c = new BatchCampaignModel();
        c.campaignId = o.get("workbook_batch_id").getAsString();
        JsonArray arr = o.getAsJsonArray("entries");
        List<BatchEntryModel> entries = new ArrayList<>();
        for (JsonElement el : arr) {
            JsonObject s = el.getAsJsonObject();
            BatchEntryModel e = new BatchEntryModel();
            e.workbookLaneId = s.get("workbook_lane_id").getAsString();
            e.traceRel = s.get("trace").getAsString();
            e.manifestRel = s.get("manifest").getAsString();
            e.velocitySeriesRel = s.get("delta_series").getAsString();
            e.configRel = s.get("config").getAsString();
            entries.add(e);
        }
        c.entries = entries.toArray(new BatchEntryModel[0]);
        return c;
    }
}
