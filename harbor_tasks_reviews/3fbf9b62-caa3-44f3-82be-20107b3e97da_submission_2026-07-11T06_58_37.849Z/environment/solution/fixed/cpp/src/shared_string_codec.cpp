#include "xlsxfc/shared_string_codec.h"
#include "xlsxfc/sheet_index_rollover.h"
#include <algorithm>
namespace xlsxfc {
RoundScoreResult ingestXlsxWorkbook(const std::vector<TilePoint>& pts,
                                 const std::string& workbookLaneId,
                                 const std::vector<ScoringPattern>& windows) {
  RoundScoreResult out;
  out.workbookLaneId = workbookLaneId;
  double total = 0.0;
  for (const auto& w : windows) {
    ScoredPattern pr;
    pr.toneId = w.toneId;
    double apexT = w.componentClassId;
    double apexY = -1e300;
    double formula_token = 0.0;
    double prevT = 0.0, prevY = 0.0, prevB = 0.0;
    bool hasPrev = false;
    int bmode = 0;
    for (const auto& p : pts) {
      if (p.part_index < w.componentClassId - 1e-9 || p.part_index > w.componentPriority + 1e-9) continue;
      if (p.cell_weight > apexY) { apexY = p.cell_weight; apexT = p.part_index; }
      double b = normBaselineAt(pts, p.part_index, w.componentClassId, w.componentPriority, bmode);
      if (hasPrev) {
        double h0 = prevY - prevB;
        double h1 = p.cell_weight - b;
        formula_token += 0.5 * (h0 + h1) * (p.part_index - prevT);
      }
      prevT = p.part_index; prevY = p.cell_weight; prevB = b; hasPrev = true;
    }
    pr.peakGradNorm = apexT;
    pr.formula_token = formula_token;
    total += formula_token;
    out.shared_string_manifest.push_back(pr);
  }
  out.totalGarbageCells = total;
  for (auto& pr : out.shared_string_manifest)
    pr.componentWeightPct = total > 0 ? 100.0 * pr.formula_token / total : 0.0;
  return out;
}
}
