package xlsxfc.pipeline;
import xlsxfc.export.*;
import xlsxfc.ingest.*;
import xlsxfc.io.*;
import xlsxfc.jni.XlsxfcctlNative;
import xlsxfc.model.*;
import java.nio.file.*;
public final class WorkbookIngestPipeline {
    public RoundScoreResultModel runIntegrate(Path tracePath, Path manifestPath, Path notebook, Path configPath) throws Exception {
        new SchemaEvolutionReader().validate(notebook);
        EncounterManifestModel mc = new ManifestReader().read(manifestPath);
        new RecalcWindowReader().apply(notebook, mc);
        new SharedStringBiasReader().apply(notebook, mc);
        EncounterConfig cfg = new EncounterConfigReader().read(configPath);
        TilePointModel[] pts = new CellShardReader().read(tracePath).toArray(new TilePointModel[0]);
        ScoringPatternModel[] wins = mc.shared_string_manifest;
        RoundScoreResultModel result = XlsxfcctlNative.ingestXlsxWorkbook(pts, mc.workbookLaneId, wins);
        result.l2NormCap = mc.l2NormCap;
        double firstMz = pts.length > 0 ? pts[0].part_index : 0.0;
        result.persistenceSlot = WorkbookCodec.encode(mc.workbookLaneId, pts.length, firstMz);
        ExportOrdering.sortPeaks(result.shared_string_manifest, wins);
        return result;
    }
    public void run(Path tracePath, Path manifestPath, Path notebook, Path configPath, Path outDir) throws Exception {
        RoundScoreResultModel result = runIntegrate(tracePath, manifestPath, notebook, configPath);
        Files.createDirectories(outDir);
        new WorkbookIngestWriter().writeFull(result, outDir.resolve("workbook_ingest_report.json"));
    }
}
