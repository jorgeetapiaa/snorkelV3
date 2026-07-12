package xlsxfc.io;
import xlsxfc.model.EncounterManifestModel;
import java.nio.file.*;
import java.util.regex.*;
public final class RecalcWindowReader {
    public void apply(Path notebook, EncounterManifestModel mc) throws Exception {
        if (mc.workbookLaneId == null || mc.workbookLaneId.isBlank()) return;
        Pattern col = Pattern.compile(
            Pattern.quote(mc.workbookLaneId) + "[^\n]*recalc_window=\\*\\*([0-9.eE+-]+)\\*\\*",
            Pattern.CASE_INSENSITIVE);
        Matcher m = col.matcher(Files.readString(notebook));
        double value = mc.l2NormCap;
        while (m.find()) value = Double.parseDouble(m.group(1));
        mc.l2NormCap = value;
    }
}
