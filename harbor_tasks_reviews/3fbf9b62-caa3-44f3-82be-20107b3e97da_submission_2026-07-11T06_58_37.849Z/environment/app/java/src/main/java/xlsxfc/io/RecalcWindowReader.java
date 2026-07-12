package xlsxfc.io;
import xlsxfc.model.EncounterManifestModel;
import java.nio.file.*;
public final class RecalcWindowReader {
    public void apply(Path notebook, EncounterManifestModel mc) throws Exception {
        if (mc.workbookLaneId == null || mc.workbookLaneId.isBlank()) return;
    }
}
