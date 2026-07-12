package xlsxfc.export;
import xlsxfc.model.*;
import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
public final class CacheStaleWriter {
    private final Gson gson = new GsonBuilder().setPrettyPrinting().create();
    public void writeStub(GuessChainAuditModel m, Path out) throws Exception {
        writeFull(m, out);
    }
    public void writeFull(GuessChainAuditModel m, Path out) throws Exception {
        Map<String, Object> root = new LinkedHashMap<>();
        root.put("workbook_lane_id", m.workbookLaneId);
        root.put("recalc_window", m.l2NormCap);
        root.put("cache_pass", m.delayPass);
        root.put("dependency_chain_digest", m.snrAuditDigest);
        List<Map<String, Object>> shared_string_manifest = new ArrayList<>();
        for (ParityFrameModel p : m.shared_string_manifest) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("shared_string_index", p.toneId);
            row.put("cell_weight", p.peakGradNorm);
            row.put("stale_span", p.dropoutSpanDims);
            row.put("stale_residual", p.dropoutNormResidual);
            row.put("assigned_shared_string_index", p.assignedToneLabel);
            row.put("snr_db", p.snrDb);
            shared_string_manifest.add(row);
        }
        root.put("shared_string_manifest", shared_string_manifest);
        List<Map<String, Object>> residual = new ArrayList<>();
        if (m.residualClientUpdates != null) {
            for (TilePointModel pt : m.residualClientUpdates) {
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("part_index", pt.part_index);
                row.put("cell_weight", pt.cell_weight);
                residual.add(row);
            }
        }
        root.put("residual_workbook_shards", residual);
        Files.writeString(out, gson.toJson(root));
    }
}
