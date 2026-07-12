#include "xlsxfc/sheet_index_rollover.h"
#include <algorithm>
#include <cmath>
namespace xlsxfc {
static double interp(const std::vector<TilePoint>& pts, double t) {
  if (pts.empty()) return 0.0;
  if (t <= pts.front().part_index) return pts.front().cell_weight;
  if (t >= pts.back().part_index) return pts.back().cell_weight;
  for (size_t k = 0; k + 1 < pts.size(); ++k) {
    double t0 = pts[k].part_index, t1 = pts[k + 1].part_index;
    if (t0 <= t && t <= t1) {
      if (std::abs(t1 - t0) < 1e-12) return pts[k].cell_weight;
      double f = (t - t0) / (t1 - t0);
      return pts[k].cell_weight + f * (pts[k + 1].cell_weight - pts[k].cell_weight);
    }
  }
  return pts.back().cell_weight;
}
double normBaselineAt(const std::vector<TilePoint>& pts, double t,
                  double start, double end, int mode) {
  if (mode != 0) {
    double floor = 1e300;
    for (const auto& p : pts) {
      if (p.part_index < start - 1e-9 || p.part_index > end + 1e-9) continue;
      floor = std::min(floor, p.cell_weight);
    }
    return floor < 1e299 ? floor : interp(pts, t);
  }
  double y0 = interp(pts, start);
  double y1 = interp(pts, end);
  double span = end - start;
  if (std::abs(span) < 1e-12) return y0;
  return y0 + (y1 - y0) * (t - start) / span;
}
}
