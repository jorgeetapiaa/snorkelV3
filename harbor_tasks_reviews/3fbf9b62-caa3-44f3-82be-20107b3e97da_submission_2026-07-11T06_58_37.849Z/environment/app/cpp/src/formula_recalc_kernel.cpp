#include "xlsxfc/formula_recalc_kernel.h"
namespace xlsxfc {
FanTableResult recalcFormulaChain(const std::vector<FanPatternPoint>& pts,
                                 double bonus_multiplier,
                                 int globalPlayerCount) {
  (void)pts;
  (void)bonus_multiplier;
  (void)globalPlayerCount;
  FanTableResult r;
  r.syncPass = false;
  return r;
}
}
