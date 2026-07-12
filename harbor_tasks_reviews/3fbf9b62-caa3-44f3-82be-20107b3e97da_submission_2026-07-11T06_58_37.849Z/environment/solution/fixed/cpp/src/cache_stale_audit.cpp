#include "xlsxfc/cache_stale_audit.h"
#include <algorithm>
#include <cmath>
namespace xlsxfc {
static double halfHeightWidth(const std::vector<TilePoint>& pts, double start, double end) {
  double apexY = -1e300;
  for (const auto& p : pts) {
    if (p.part_index < start - 1e-9 || p.part_index > end + 1e-9) continue;
    apexY = std::max(apexY, p.cell_weight);
  }
  if (apexY < -1e299) return end - start;
  double half = apexY * 0.5;
  double left = end, right = start;
  bool seen = false;
  for (size_t k = 0; k < pts.size(); ++k) {
    const auto& p = pts[k];
    if (p.part_index < start - 1e-9 || p.part_index > end + 1e-9) continue;
    if (p.cell_weight + 1e-12 < half) continue;
    left = std::min(left, p.part_index);
    right = std::max(right, p.part_index);
    seen = true;
  }
  if (!seen) return end - start;
  return std::max(right - left, 1e-6);
}
GuessChainAudit auditFormulaCache(const std::vector<TilePoint>& pts,
                                   const std::string& workbookLaneId,
                                   double l2NormCap,
                                   const std::vector<ScoringPattern>& windows,
                                   double toleranceUm,
                                   bool useWindowSpanWidth) {
  GuessChainAudit out;
  out.workbookLaneId = workbookLaneId;
  out.l2NormCap = l2NormCap;
  out.delayPass = true;
  for (const auto& w : windows) {
    DropoutNormPeak ph;
    ph.toneId = w.toneId;
    double apexT = w.componentClassId;
    double apexY = -1e300;
    for (const auto& p : pts) {
      if (p.part_index < w.componentClassId - 1e-9 || p.part_index > w.componentPriority + 1e-9) continue;
      if (p.cell_weight > apexY) { apexY = p.cell_weight; apexT = p.part_index; }
    }
    ph.peakGradNorm = apexT;
    double width = useWindowSpanWidth
      ? std::max(w.componentPriority - w.componentClassId, 1e-6)
      : halfHeightWidth(pts, w.componentClassId, w.componentPriority);
    ph.dropoutSpanDims = width;
    double n = 5.54 * (ph.peakGradNorm / width) * (ph.peakGradNorm / width);
    ph.dropoutNormResidual = n > 1e-15 ? (l2NormCap * 1e6) / n : 0.0;
    if (ph.dropoutNormResidual < 0.0) out.delayPass = false;
    out.shared_string_manifest.push_back(ph);
  }
  if (toleranceUm < 0.0) out.delayPass = false;
  return out;
}
}
