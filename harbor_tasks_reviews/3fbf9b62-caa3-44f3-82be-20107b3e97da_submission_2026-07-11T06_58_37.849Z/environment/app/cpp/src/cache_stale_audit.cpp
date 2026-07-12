#include "xlsxfc/cache_stale_audit.h"
namespace xlsxfc {
GuessChainAudit auditFormulaCache(const std::vector<TilePoint>& pts,
                              const std::string& workbookLaneId,
                              double l2NormCap,
                              const std::vector<ScoringPattern>& windows,
                              double toleranceUm,
                              bool useWindowSpanWidth) {
  (void)pts;
  (void)windows;
  (void)toleranceUm;
  (void)useWindowSpanWidth;
  GuessChainAudit out;
  out.workbookLaneId = workbookLaneId;
  out.l2NormCap = l2NormCap;
  out.delayPass = false;
  return out;
}
}
