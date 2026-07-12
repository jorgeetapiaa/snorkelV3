package xlsxfc.pipeline;
import xlsxfc.export.*;
import xlsxfc.io.*;
import xlsxfc.jni.XlsxfcctlNative;
import xlsxfc.model.*;
import java.nio.file.*;
public final class FormulaRecalcPipeline {
    public FanTableResultModel runFit(Path seriesPath, Path manifestPath, Path notebook, Path configPath) throws Exception {
        new SchemaEvolutionReader().validate(notebook);
        EncounterManifestModel mc = new ManifestReader().read(manifestPath);
        new SharedStringBiasReader().apply(notebook, mc);
        EncounterConfig cfg = new EncounterConfigReader().read(configPath);
        FanPatternPointModel[] pts = new DependencySeriesReader().read(seriesPath).toArray(new FanPatternPointModel[0]);
        double flowCorr = new SheetIndexRolloverReader().read(notebook, mc.bracketId);
        if (Math.abs(flowCorr) > 1e-12) {
            for (FanPatternPointModel p : pts) p.toneFreqHz *= flowCorr;
        }
        FanTableResultModel result = XlsxfcctlNative.recalcFormulaChain(pts, mc.dPUm, mc.globalPlayerCount);
        result.workbookLaneId = mc.workbookLaneId;
        return result;
    }
    public void run(Path seriesPath, Path manifestPath, Path notebook, Path configPath, Path outDir) throws Exception {
        FanTableResultModel result = runFit(seriesPath, manifestPath, notebook, configPath);
        Files.createDirectories(outDir);
        new FormulaRecalcWriter().writeFull(result, outDir.resolve("formula_recalc_audit.json"));
    }
}
