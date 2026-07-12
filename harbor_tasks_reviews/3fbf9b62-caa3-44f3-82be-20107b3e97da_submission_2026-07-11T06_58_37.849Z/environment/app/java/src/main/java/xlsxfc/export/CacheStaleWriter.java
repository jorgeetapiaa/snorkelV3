package xlsxfc.export;
import xlsxfc.model.*;
import java.nio.file.*;
public final class CacheStaleWriter {
    public void writeFull(GuessChainAuditModel m, Path out) throws Exception {
        Files.writeString(out, "{}\n");
    }
}
