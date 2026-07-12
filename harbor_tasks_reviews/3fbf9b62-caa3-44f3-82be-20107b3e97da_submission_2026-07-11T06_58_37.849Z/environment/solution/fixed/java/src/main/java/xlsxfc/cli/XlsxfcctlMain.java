package xlsxfc.cli;
import xlsxfc.pipeline.*;
import xlsxfc.batch.*;
import java.nio.file.*;
import java.util.*;
public final class XlsxfcctlMain {
    public static void main(String[] args) throws Exception {
        if (args.length == 0) { usage(); System.exit(2); }
        Map<String, String> f = parse(args);
        switch (args[0]) {
            case "ingest-xlsx-workbook" -> {
                new WorkbookIngestPipeline().run(
                    Path.of(f.get("--workbook-shard")),
                    Path.of(f.get("--manifest")),
                    Path.of(f.get("--rulebook")),
                    Path.of(f.get("--config")),
                    Path.of(f.get("--out")));
                System.out.println("XLSXFC_INGEST_OK");
            }
            case "recalc-formula-chain" -> {
                new FormulaRecalcPipeline().run(
                    Path.of(f.get("--dependency-series")),
                    Path.of(f.get("--manifest")),
                    Path.of(f.get("--rulebook")),
                    Path.of(f.get("--config")),
                    Path.of(f.get("--out")));
                System.out.println("XLSXFC_RECALC_OK");
            }
            case "export-recalc-manifest" -> {
                new RecalcManifestPipeline().run(
                    Path.of(f.get("--batch-manifest")),
                    Path.of(f.get("--rulebook")),
                    Path.of(f.get("--fixtures-root")),
                    Path.of(f.get("--out")));
                System.out.println("XLSXFC_MANIFEST_OK");
            }
            case "audit-formula-cache" -> {
                new CacheStalePipeline().run(
                    Path.of(f.get("--workbook-shard")),
                    Path.of(f.get("--manifest")),
                    Path.of(f.get("--rulebook")),
                    Path.of(f.get("--config")),
                    Path.of(f.get("--out")));
                System.out.println("XLSXFC_CACHE_OK");
            }
            default -> { usage(); System.exit(2); }
        }
    }
    private static Map<String, String> parse(String[] args) {
        Map<String, String> m = new HashMap<>();
        for (int i = 1; i + 1 < args.length; i += 2) m.put(args[i], args[i + 1]);
        return m;
    }
    private static void usage() {
        System.err.println("usage: excel-xlsx-formula-cache ingest-xlsx-workbook --workbook-shard T --manifest M --rulebook NB --config C --out O");
        System.err.println("       excel-xlsx-formula-cache recalc-formula-chain --dependency-series V --manifest M --rulebook NB --config C --out O");
        System.err.println("       excel-xlsx-formula-cache export-recalc-manifest --batch-manifest B --rulebook NB --fixtures-root R --out O");
        System.err.println("       excel-xlsx-formula-cache audit-formula-cache --workbook-shard T --manifest M --rulebook NB --config C --out O");
    }
}
