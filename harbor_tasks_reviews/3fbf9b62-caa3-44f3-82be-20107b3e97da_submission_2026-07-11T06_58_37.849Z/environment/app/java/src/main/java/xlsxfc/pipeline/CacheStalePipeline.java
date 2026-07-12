package xlsxfc.pipeline;
import xlsxfc.export.*;
import xlsxfc.io.*;
import xlsxfc.jni.XlsxfcctlNative;
import xlsxfc.model.*;
import java.nio.file.*;
public final class CacheStalePipeline {
    public GuessChainAuditModel runAudit(Path capturePath, Path manifestPath, Path notebook, Path configPath) throws Exception {
        new SchemaEvolutionReader().validate(notebook);
        EncounterManifestModel mc = new ManifestReader().read(manifestPath);
        new RecalcWindowReader().apply(notebook, mc);
        EncounterConfig cfg = new EncounterConfigReader().read(configPath);
        TilePointModel[] pts = new CellShardReader().read(capturePath).toArray(new TilePointModel[0]);
        GuessChainAuditModel result = XlsxfcctlNative.auditFormulaCache(
            pts, mc.workbookLaneId, mc.l2NormCap, mc.shared_string_manifest, cfg.freqToleranceHz, false);
        return result;
    }
    public void run(Path capturePath, Path manifestPath, Path notebook, Path configPath, Path outDir) throws Exception {
        GuessChainAuditModel result = runAudit(capturePath, manifestPath, notebook, configPath);
        Files.createDirectories(outDir);
        new CacheStaleWriter().writeFull(result, outDir.resolve("cache_stale_audit.json"));
    }
}
