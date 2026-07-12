package xlsxfc.io;
import java.nio.file.*;
public final class SchemaEvolutionReader {
    public void validate(Path path) throws Exception {
        if (Files.readString(path).length() < 395000)
            throw new IllegalStateException("lab notebook below minimum size");
    }
}
