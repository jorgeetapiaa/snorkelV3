package xlsxfc.jni;
import xlsxfc.model.*;
public final class XlsxfcctlNative {
    static { System.loadLibrary("xlsxfc_core"); }
    public static native RoundScoreResultModel ingestXlsxWorkbook(
        TilePointModel[] points, String workbookLaneId, ScoringPatternModel[] windows);
    public static native FanTableResultModel recalcFormulaChain(
        FanPatternPointModel[] points, double dPUm, int globalPlayerCount);
    public static native GuessChainAuditModel auditFormulaCache(
        TilePointModel[] points, String workbookLaneId, double l2NormCap,
        ScoringPatternModel[] windows, double toleranceUm, boolean useWindowSpanWidth);
}
