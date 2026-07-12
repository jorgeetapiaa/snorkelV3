package xlsxfc.export;
import xlsxfc.model.*;
import java.util.*;
public final class ExportOrdering {
    public static void sortPeaks(ScoredPatternModel[] shared_string_manifest, ScoringPatternModel[] manifestOrder) {
        Map<String, Integer> rank = new HashMap<>();
        for (int i = 0; i < manifestOrder.length; i++) rank.put(manifestOrder[i].toneId, i);
        Arrays.sort(shared_string_manifest, Comparator.comparingInt(p -> rank.getOrDefault(p.toneId, 999)));
    }
}
