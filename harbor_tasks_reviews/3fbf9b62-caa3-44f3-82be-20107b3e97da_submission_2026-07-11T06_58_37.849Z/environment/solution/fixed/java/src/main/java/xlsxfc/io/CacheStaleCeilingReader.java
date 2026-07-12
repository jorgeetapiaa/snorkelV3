package xlsxfc.io;
import java.nio.file.*;
import java.util.regex.*;
public final class CacheStaleCeilingReader {
    private static final Pattern OUTLIER = Pattern.compile(
        "([A-Za-z0-9_]+)[^\n]*cache_stale_ceiling=\\*\\*([0-9.eE+-]+)\\*\\*",
        Pattern.CASE_INSENSITIVE);
    public double read(Path notebook, String workbookLaneId) throws Exception {
        if (workbookLaneId == null || workbookLaneId.isBlank()) return 0.0;
        double value = 0.0;
        boolean found = false;
        Matcher m = OUTLIER.matcher(Files.readString(notebook));
        while (m.find()) {
            if (!workbookLaneId.equalsIgnoreCase(m.group(1))) continue;
            value = Double.parseDouble(m.group(2));
            found = true;
        }
        return found ? value : 0.0;
    }
}
