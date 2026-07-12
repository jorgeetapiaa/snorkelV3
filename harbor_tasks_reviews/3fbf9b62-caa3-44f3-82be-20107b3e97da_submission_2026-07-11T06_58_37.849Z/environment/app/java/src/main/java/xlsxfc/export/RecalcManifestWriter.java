package xlsxfc.export;
import xlsxfc.model.FanTableResultModel;
import java.nio.file.*;
import java.util.List;
public final class RecalcManifestWriter {
    public void writeFull(String campaignId, int entryCount, boolean allPass,
                          double meanRss, double worstRss,
                          List<FanTableResultModel> fits, List<Boolean> passFlags, Path out) throws Exception {
        Files.writeString(out, "{}\n");
    }
}
