package xlsxfc.io;
import com.google.gson.*;
import xlsxfc.model.EncounterConfig;
import java.nio.file.*;
public final class EncounterConfigReader {
    public EncounterConfig read(Path path) throws Exception {
        JsonObject o = JsonParser.parseString(Files.readString(path)).getAsJsonObject();
        EncounterConfig c = new EncounterConfig();
        c.rtToleranceMin = o.get("part_index_tolerance").getAsDouble();
        c.componentWeightPctTolerance = o.get("cache_share_pct_tolerance").getAsDouble();
        c.rssTolerance = o.get("recalc_tolerance").getAsDouble();
        c.aToleranceUm = o.get("recalc_intercept_tolerance").getAsDouble();
        c.bToleranceFrac = o.get("recalc_slope_tolerance_frac").getAsDouble();
        c.cToleranceFrac = o.get("recalc_curvature_tolerance_frac").getAsDouble();
        c.rssLimit = o.has("rss_limit") ? o.get("rss_limit").getAsDouble() : 500.0;
        c.freqToleranceHz = o.has("part_index_tolerance") ? o.get("part_index_tolerance").getAsDouble() : 3.5;
        return c;
    }
}
