package xlsxfc.io;
import xlsxfc.model.EncounterManifestModel;
import java.nio.file.*;
import java.util.regex.*;
public final class SharedStringBiasReader {
    public void apply(Path notebook, EncounterManifestModel mc) throws Exception {
        if (mc.workbookLaneId == null || mc.workbookLaneId.isBlank()) return;
        Pattern dp = Pattern.compile(
            Pattern.quote(mc.workbookLaneId) + "[^\n]*bonus_multiplier=\\*\\*([0-9.eE+-]+)\\*\\*",
            Pattern.CASE_INSENSITIVE);
        Matcher m = dp.matcher(Files.readString(notebook));
        double value = mc.dPUm;
        while (m.find()) value = Double.parseDouble(m.group(1));
        mc.dPUm = value;
    }
}
