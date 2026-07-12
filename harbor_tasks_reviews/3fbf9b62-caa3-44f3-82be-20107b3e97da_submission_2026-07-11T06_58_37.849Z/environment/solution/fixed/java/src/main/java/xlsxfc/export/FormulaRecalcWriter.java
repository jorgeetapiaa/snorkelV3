package xlsxfc.export;
import xlsxfc.model.FanTableResultModel;
import com.google.gson.*;
import java.nio.file.*;
public final class FormulaRecalcWriter {
    public void writeFull(FanTableResultModel r, Path out) throws Exception {
        JsonObject root = new JsonObject();
        root.addProperty("workbook_lane_id", r.workbookLaneId);
        root.addProperty("recalc_intercept", r.weightIntercept);
        root.addProperty("recalc_slope", r.weightSlope);
        root.addProperty("recalc_curvature", r.weightCurvature);
        root.addProperty("bonus_multiplier", r.toneCount);
        root.addProperty("residual_sum_squares", r.residualSumSquares);
        root.addProperty("recalc_pass", r.syncPass);
        Files.writeString(out, new GsonBuilder().setPrettyPrinting().create().toJson(root) + "\n");
    }
    public void emitPartial(FanTableResultModel r, Path out) throws Exception {
        Files.writeString(out, "{}\n");
    }
}
