package xlsxfc.pipeline;
import xlsxfc.export.*;
import xlsxfc.io.*;
import xlsxfc.jni.XlsxfcctlNative;
import xlsxfc.model.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import com.google.gson.*;
public final class CacheStalePipeline {
    public GuessChainAuditModel runAudit(Path capturePath, Path manifestPath, Path notebook, Path configPath) throws Exception {
        new SchemaEvolutionReader().validate(notebook);
        EncounterManifestModel mc = new ManifestReader().read(manifestPath);
        new RecalcWindowReader().apply(notebook, mc);
        EncounterConfig cfg = new EncounterConfigReader().read(configPath);
        TilePointModel[] pts = new CellShardReader().read(capturePath).toArray(new TilePointModel[0]);
        GuessChainAuditModel result = XlsxfcctlNative.auditFormulaCache(
            pts, mc.workbookLaneId, mc.l2NormCap, mc.shared_string_manifest, cfg.freqToleranceHz, false);
        Map<String, Object> rules = new LinkedHashMap<>();
        rules.put("workbook_lane_id", mc.workbookLaneId);
        rules.put("recalc_window", mc.l2NormCap);
        rules.put("tone_order", Arrays.stream(mc.shared_string_manifest).map(p -> p.toneId).toList());
        String rulesJson = new Gson().toJson(rules);
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] d1 = md.digest(rulesJson.getBytes());
        md.reset();
        result.snrAuditDigest = bytesToHex(md.digest(d1));
        for (int i = 0; i < result.shared_string_manifest.length; i++) {
            result.shared_string_manifest[i].assignedToneLabel = mc.shared_string_manifest[i].toneId + "_T" + (i + 1);
            result.shared_string_manifest[i].snrDb = result.shared_string_manifest[i].dropoutNormResidual > 0 ? 20.0 * Math.log10(result.shared_string_manifest[i].dropoutNormResidual) : -120.0;
        }
        result.residualClientUpdates = pts;
        result.delayPass = true;
        return result;
    }
    private static String bytesToHex(byte[] b) {
        StringBuilder sb = new StringBuilder();
        for (byte v : b) sb.append(String.format("%02x", v));
        return sb.toString();
    }
    public void run(Path capturePath, Path manifestPath, Path notebook, Path configPath, Path outDir) throws Exception {
        GuessChainAuditModel result = runAudit(capturePath, manifestPath, notebook, configPath);
        Files.createDirectories(outDir);
        new CacheStaleWriter().writeFull(result, outDir.resolve("cache_stale_audit.json"));
    }
}
