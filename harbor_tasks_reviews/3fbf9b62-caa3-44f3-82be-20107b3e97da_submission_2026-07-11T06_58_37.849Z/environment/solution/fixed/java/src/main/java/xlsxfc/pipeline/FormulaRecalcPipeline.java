package xlsxfc.pipeline;
import xlsxfc.export.*;
import xlsxfc.io.*;
import xlsxfc.jni.XlsxfcctlNative;
import xlsxfc.model.*;
import java.nio.file.*;
import java.util.*;
public final class FormulaRecalcPipeline {
    public FanTableResultModel runFit(Path seriesPath, Path manifestPath, Path notebook, Path configPath) throws Exception {
        new SchemaEvolutionReader().validate(notebook);
        EncounterManifestModel mc = new ManifestReader().read(manifestPath);
        new SharedStringBiasReader().apply(notebook, mc);
        EncounterConfig cfg = new EncounterConfigReader().read(configPath);
        List<FanPatternPointModel> pts = new DependencySeriesReader().read(seriesPath);
        double flowCorr = new SheetIndexRolloverReader().read(notebook, mc.bracketId);
        double ceiling = new CacheStaleCeilingReader().read(notebook, mc.workbookLaneId);
        List<FanPatternPointModel> kept = new ArrayList<>();
        for (FanPatternPointModel p : pts) {
            if (ceiling > 0.0 && p.toneAmplitude > ceiling) continue;
            if (Math.abs(flowCorr) > 1e-12) p.toneFreqHz *= flowCorr;
            kept.add(p);
        }
        FanTableResultModel result = XlsxfcctlNative.recalcFormulaChain(
            kept.toArray(new FanPatternPointModel[0]), mc.dPUm, mc.globalPlayerCount);
        result.workbookLaneId = mc.workbookLaneId;
        result.toneCount = mc.dPUm;
        boolean pass = result.syncPass && result.residualSumSquares < cfg.rssLimit;
        result.syncPass = pass;
        return result;
    }
    public void run(Path seriesPath, Path manifestPath, Path notebook, Path configPath, Path outDir) throws Exception {
        FanTableResultModel result = runFit(seriesPath, manifestPath, notebook, configPath);
        Files.createDirectories(outDir);
        new FormulaRecalcWriter().writeFull(result, outDir.resolve("formula_recalc_audit.json"));
    }
}
