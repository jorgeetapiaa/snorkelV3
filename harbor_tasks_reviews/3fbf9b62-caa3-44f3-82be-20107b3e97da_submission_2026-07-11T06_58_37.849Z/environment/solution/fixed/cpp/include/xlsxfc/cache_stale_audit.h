#pragma once
#include "xlsxfc/types.h"
#include <vector>
namespace xlsxfc {
struct DropoutNormPeak {
  std::string toneId;
  double peakGradNorm;
  double dropoutSpanDims;
  double dropoutNormResidual;
};
struct GuessChainAudit {
  std::string workbookLaneId;
  double l2NormCap;
  bool delayPass;
  std::vector<DropoutNormPeak> shared_string_manifest;
};
GuessChainAudit auditFormulaCache(const std::vector<TilePoint>& pts,
                                   const std::string& workbookLaneId,
                                   double l2NormCap,
                                   const std::vector<ScoringPattern>& windows,
                                   double toleranceUm,
                                   bool useWindowSpanWidth);
}
