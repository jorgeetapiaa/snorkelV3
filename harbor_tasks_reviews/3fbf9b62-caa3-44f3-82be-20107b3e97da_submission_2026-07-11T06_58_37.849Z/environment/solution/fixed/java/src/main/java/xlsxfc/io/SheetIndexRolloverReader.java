package xlsxfc.io;
import java.nio.file.*;
import java.util.regex.*;
public final class SheetIndexRolloverReader {
    private static final Pattern FLOW = Pattern.compile(
        "([A-Z0-9_]+)[^\n]*shared_string_bias=\\*\\*(-?[0-9.eE+-]+)\\*\\*", Pattern.CASE_INSENSITIVE);
    public double read(Path notebook, String bracketId) throws Exception {
        double value = 0.0;
        boolean found = false;
        Matcher m = FLOW.matcher(Files.readString(notebook));
        while (m.find()) {
            if (!bracketId.equalsIgnoreCase(m.group(1))) continue;
            value = Double.parseDouble(m.group(2));
            found = true;
        }
        return found ? value : 0.0;
    }
}
