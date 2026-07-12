package xlsxfc.export;
import xlsxfc.model.FanTableResultModel;
import java.nio.file.*;
public final class FormulaRecalcWriter {
    public void writeFull(FanTableResultModel r, Path out) throws Exception {
        Files.writeString(out, "{}\n");
    }
}
