package xlsxfc.io;
import xlsxfc.model.FanPatternPointModel;
import java.nio.file.*;
import java.util.*;
public final class DependencySeriesReader {
    public List<FanPatternPointModel> read(Path path) throws Exception {
        List<FanPatternPointModel> out = new ArrayList<>();
        for (String line : Files.readAllLines(path)) {
            if (line.startsWith("delta_lag_ms,") || line.startsWith("tone_part_index,")) continue;
            String[] p = line.split(",");
            FanPatternPointModel pt = new FanPatternPointModel();
            pt.toneFreqHz = Double.parseDouble(p[0].trim());
            pt.toneAmplitude = Double.parseDouble(p[1].trim());
            out.add(pt);
        }
        out.sort((a,b)->Double.compare(b.toneFreqHz, a.toneFreqHz));
        return out;
    }
}
