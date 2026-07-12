package xlsxfc.io;
import xlsxfc.model.TilePointModel;
import java.nio.file.*;
import java.util.*;
public final class CellShardReader {
    public List<TilePointModel> read(Path path) throws Exception {
        List<TilePointModel> out = new ArrayList<>();
        for (String line : Files.readAllLines(path)) {
            if (line.startsWith("part_index,")) continue;
            String[] p = line.split(",");
            TilePointModel pt = new TilePointModel();
            pt.part_index = Double.parseDouble(p[0].trim());
            pt.cell_weight = Double.parseDouble(p[1].trim());
            out.add(pt);
        }
        out.sort((a,b)->Double.compare(a.part_index, b.part_index));
        return out;
    }
}
