package xlsxfc.batch;
import xlsxfc.export.*;
import xlsxfc.model.*;
import xlsxfc.pipeline.*;
import xlsxfc.io.*;
import java.nio.file.*;
import java.util.*;
public final class RecalcManifestPipeline {
    public void run(Path batchManifest, Path notebook, Path fixturesRoot, Path outDir) throws Exception {
        BatchCampaignModel campaign = new BatchManifestReader().read(batchManifest);
        WorkbookIngestPipeline integ = new WorkbookIngestPipeline();
        FormulaRecalcPipeline fit = new FormulaRecalcPipeline();
        List<FanTableResultModel> fits = new ArrayList<>();
        List<Boolean> passFlags = new ArrayList<>();
        boolean allPass = true;
        double rssSum = 0.0;
        double worstRss = 0.0;
        for (BatchEntryModel entry : campaign.entries) {
            integ.runIntegrate(
                fixturesRoot.resolve(entry.traceRel),
                fixturesRoot.resolve(entry.manifestRel),
                notebook,
                fixturesRoot.resolve(entry.configRel));
            FanTableResultModel one = fit.runFit(
                fixturesRoot.resolve(entry.velocitySeriesRel),
                fixturesRoot.resolve(entry.manifestRel),
                notebook,
                fixturesRoot.resolve(entry.configRel));
            fits.add(one);
            passFlags.add(one.syncPass);
            rssSum += one.residualSumSquares;
            worstRss = Math.max(worstRss, one.residualSumSquares);
            allPass = allPass && one.syncPass;
        }
        Files.createDirectories(outDir);
        FanTableResultModel merged = fits.isEmpty() ? new FanTableResultModel() : fits.get(fits.size() - 1);
        merged.syncPass = allPass;
        new FormulaRecalcWriter().writeFull(merged, outDir.resolve("formula_recalc_audit.json"));
        double meanRss = fits.isEmpty() ? 0.0 : rssSum / fits.size();
        new RecalcManifestWriter().writeFull(campaign.campaignId, fits.size(), allPass, meanRss, worstRss, fits, passFlags, Arrays.asList(campaign.entries), fixturesRoot, outDir.resolve("recalc_manifest_bundle.json"));
    }
}
